"""Re-aggregate the completed AST study of the paper and draw the blind validation sample.

Writes results/empirical/operation_inventory.csv (sites and entry-site pairs by operation, phase, mode and
OpenZeppelin provenance, with the G/M/U shares of Section 5 and Appendix B) and, unless --table-only,
the validation sample in empirical/validation/ (sample_blind.csv, sample_key.csv, sampling_record.json).
Every corpus file is checked against the content hash stored by the analyzer.
Usage: python3 empirical/inventory_and_sample.py --db path/to/ac_ast_results.sqlite --corpus path/to/zellic [--table-only]"""
import argparse
from bisect import bisect_right
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
import csv
from dataclasses import dataclass
import hashlib
import heapq
import json
import os
from pathlib import Path
import random
import re
import sqlite3
import sys
import time
import types
import zlib

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
VALIDATION = HERE / "validation"
sys.path.insert(0, str(HERE))
import ac_ast
DB = None      # set from --db
CORPUS = None  # set from --corpus
# The analyzer in this repository differs from the analyzed revision only in its paths (see the header of ac_ast.py).
ANALYZED_REVISION = "2be05b7a72a557bae1a62d761a5182f919bc46051b1eba0e34f1259b8300b8c5"

STUDY = "a8827e47de2976839549f8a5b9cb1b22130bebfff38928bfca9e5265013f416f"
REFERENCE_STUDY = "deb02496fd06929bd4fa7f3b2575f9da8ded368dab76f02c4a34b88b4a6ba869"
SEED = 20261219
PHASES = ("runtime", "constructor")
LABELS = ("guarded_only", "mixed", "without_only")
QUOTAS = {"guarded_only": 25, "mixed": 25, "without_only": 25,
          "no_observed_entry": 15, "incomplete_coverage": 10}
CATEGORIES = ("ownership", "mint", "burn", "upgrade", "pause", "unpause",
              "role_management_name_only", "selfdestruct_name_only", "transfer_or_send_name_only")
UNITS = ("typed_unit", "file_fallback")
GET_RUN = "SELECT status, configuration, summary FROM ast_direct_runs WHERE study=?"
GET_FILES = """SELECT path, mode, status, sha256, evidence FROM ast_direct_files
               WHERE study=? ORDER BY path"""
OZ_PATTERNS = [
    re.compile(r"(?:^|/)(?:@openzeppelin|openzeppelin)/contracts(?:-upgradeable)?/", re.I),
    re.compile(r"(?:^|/)openzeppelin-contracts(?:-upgradeable)?/"
               r"(?:contracts/|(?:access|finance|governance|interfaces|metatx|proxy|security|token|utils)/)", re.I),
    re.compile(r"(?:^|/)openzeppelin-(?:solidity|eth)(?:-\d+\.\d+\.\d+)?/contracts/", re.I),
]
SOURCE_MARKER = re.compile(
    rb'^[ \t]*//[ \t]*(?:file|source)[ \t]*:[ \t]*["\']?([^\r\n"\']+?\.sol)(?=["\']?[ \t]*\r?$)',
    re.M | re.I,
)
NEWLINE = re.compile(rb"\r\n|\n|\r")


def database():
    path = Path(DB)
    return sqlite3.connect(path.as_uri() + "?mode=ro", uri=True, timeout=60)


def digest(payload):
    return hashlib.sha256(payload).hexdigest()


def is_oz(path):
    return any(pattern.search(path) for pattern in OZ_PATTERNS)


def label(mask):
    if mask == 0:
        return "no_observed_entry"
    if mask & 1 == 0:
        return "guarded_only"
    return "mixed" if mask > 1 else "without_only"


def get_stratum(masks, flagged):
    if not any(masks.values()):
        return "no_observed_entry"
    if flagged:
        return "incomplete_coverage"
    if masks["runtime"]:
        return label(masks["runtime"])
    return None


@dataclass(frozen=True)
class Site:
    path: str
    uid: int | str
    span: str
    unit: str
    stratum: str
    categories: tuple[str, ...]
    rank: int

    @property
    def key(self):
        return self.path, self.uid


def add_candidates(pools, local):
    for bucket, candidates in local.items():
        heap = pools[bucket]
        # At most the two best sites from a file in each bucket can be eligible.
        for hit in sorted(candidates, key=lambda hit: hit.rank)[:2]:
            record = (-hit.rank, hit)
            if len(heap) < 160:
                heapq.heappush(heap, record)
            elif heap[0][0] < -hit.rank:
                heapq.heapreplace(heap, record)


def inventory(config, cached):
    root = Path(CORPUS)
    manifest_bytes = ac_ast.LIST.read_bytes()
    assert digest(manifest_bytes) == config["manifest"]
    manifest = {line.removeprefix("./smart-contract-fiesta/")
                for line in manifest_bytes.decode().splitlines() if line.strip()}
    if len(manifest) != 181717 or cached["files"] != len(manifest):
        raise RuntimeError("Manifest cardinality mismatch")
    pools = defaultdict(list)
    population = Counter()
    operation_counts = Counter()
    totals = Counter()
    paths_seen = set()
    hashes_seen = set()
    evidence_bytes = 0

    def tally(mode, origin, phase, unit, categories, result, incomplete=False):
        for lane in (mode, "combined"):
            for population_name in ("all", origin):
                for cat in categories:
                    key = (population_name, lane, phase, unit, cat)
                    operation_counts[key, result] += 1
                    if incomplete:
                        operation_counts[key, "incomplete"] += 1

    with database() as db:
        reference = dict(db.execute("SELECT path,sha256 FROM ast_direct_files WHERE study=?",
                                    (REFERENCE_STUDY,)))
        if set(reference) != manifest:
            raise RuntimeError("Frozen reference manifest mismatch")
        for path, mode, status, sha, blob in db.execute(GET_FILES, (STUDY,)):
            if path not in manifest or path in paths_seen:
                raise RuntimeError("Unexpected or duplicate manifest row")
            paths_seen.add(path)
            raw = (root / path).read_bytes()
            if digest(raw) != sha or sha != reference[path] or sha in hashes_seen:
                raise RuntimeError(f"Source SHA-256 mismatch or duplicate: {path}")
            hashes_seen.add(sha)
            totals[mode, status] += 1
            if (status == "ok") != bool(blob):
                raise RuntimeError(f"Status/evidence inconsistency: {path}")
            if blob is None:
                continue
            evidence_bytes += len(blob)
            d = json.loads(zlib.decompress(blob))
            sites = {}
            path_oz = is_oz(path)
            markers = [] if path_oz or not d["sites"] else [
                (m.start(), is_oz(m[1].decode("utf-8", errors="replace")))
                for m in SOURCE_MARKER.finditer(raw)
            ]
            starts = [p for p, _ in markers]
            for uid, span, cats in d["sites"]:
                offset, length, source_num = map(int, span.split(":"))
                if uid in sites or min(offset, length, source_num) < 0 or offset + length > len(raw):
                    raise RuntimeError(f"Invalid operation source range or duplicate ID: {path} {uid}")
                index = bisect_right(starts, offset) - 1
                block_oz = index >= 0 and markers[index][1]
                origin = "openzeppelin_identified" if path_oz or block_oz else "unidentified"
                sites[uid] = (span, cats, origin)
                tally(mode, origin, "inventory", "site", cats, "total")
            masks = defaultdict(int)
            flags = set()
            pairs = set()
            for phase, context, entry, uid, mask, reasons, cats, entry_file in d["pairs"]:
                key = (phase, context, entry, uid)
                if (key in pairs or phase not in PHASES or not 1 <= mask <= 255
                        or uid not in sites or not cats.keys() <= sites[uid][1].keys()):
                    raise RuntimeError(f"Invalid or duplicate pair: {path} {key}")
                pairs.add(key)
                masks[phase, uid] |= mask
                if reasons:
                    flags.add((phase, uid))
                tally(mode, sites[uid][2], phase, "pair", cats, label(mask), bool(reasons))

            local = defaultdict(list)
            for uid, (span, cats, origin) in sites.items():
                site_masks = {phase: masks[phase, uid] for phase in PHASES}
                for phase, mask in site_masks.items():
                    if mask:
                        tally(mode, origin, phase, "site", cats, label(mask), (phase, uid) in flags)
                stratum = get_stratum(site_masks, any((phase, uid) in flags for phase in PHASES))
                if stratum is None:
                    population["constructor_only_ineligible", mode, "*"] += 1
                    continue
                rank = int.from_bytes(hashlib.blake2b(
                    f"{SEED}:{path}:{uid}".encode(), digest_size=16).digest())
                cat_keys = tuple(sorted(cats))
                hit = Site(path, uid, span, mode, stratum, cat_keys, rank)
                for category in ("*", *cat_keys):
                    bucket = (stratum, mode, category)
                    population[bucket] += 1
                    local[bucket].append(hit)
            add_candidates(pools, local)

    assert paths_seen == manifest
    assert len(hashes_seen) == len(manifest)
    assert [[*key, count] for key, count in sorted(totals.items())] == cached["status"]
    assert evidence_bytes == cached["evidence_bytes"]
    checked = 0
    for mode, phase, unit, cat, level, policy, row in cached["aggregates"]:
        if level != "all_evidence" or policy != "all" or phase not in (*PHASES, "inventory"):
            continue
        key = ("all", mode, phase, unit, cat)
        if phase == "inventory":
            assert operation_counts[key, "total"] == row["total"]
        else:
            assert sum(operation_counts[key, name] for name in LABELS) == row["total"]
            for name in (*LABELS, "incomplete"):
                assert operation_counts[key, name] == row.get(name, 0), (key, name)
        checked += 1
    return root, pools, population, operation_counts, totals, checked


def draw(pools, population):
    capacities = {s: min(n, sum(population[s, unit, "*"] for unit in UNITS))
                  for s, n in QUOTAS.items()}
    minima = {c: min(3, sum(population[s, unit, c] for s in QUOTAS for unit in UNITS))
              for c in CATEGORIES}
    total = sum(capacities.values())
    state_limit = total // 3
    categories = {
        c: list({hit for (s, u, cat), heap in pools.items() if cat == c for _, hit in heap})
        for c in CATEGORIES
    }
    by_cell = {(s, u): list({hit for (st, un, _), heap in pools.items() if st == s and un == u
                             for _, hit in heap})
               for s in QUOTAS for u in UNITS}
    all_hits = {item for hits in by_cell.values() for item in hits}
    for slack in range(6):
        for attempt in range(60):
            rng = random.Random(SEED + attempt)
            ranks = ({i: i.rank for i in all_hits} if attempt == 0 else
                     {i: rng.getrandbits(128) for i in sorted(all_hits, key=lambda hit: hit.rank)})
            by_stratum = Counter()
            units = Counter()
            paths = Counter()
            seen_cats = Counter()
            selected = []
            seen = set()
            budget = {UNITS[0]: (total + 1)//2 + slack, UNITS[1]: total//2 + slack}

            def available(hit):
                return (hit.key not in seen and paths[hit.path] < 2
                        and units[hit.unit] < budget[hit.unit]
                        and by_stratum[hit.stratum] < capacities[hit.stratum]
                        and ("state_write" not in hit.categories or seen_cats["state_write"] < state_limit))

            def choose(hit):
                selected.append(hit)
                seen.add(hit.key)
                units[hit.unit] += 1
                paths[hit.path] += 1
                by_stratum[hit.stratum] += 1
                seen_cats.update(hit.categories)

            for cat in sorted(CATEGORIES, key=lambda c: (len(categories[c]), c)):
                for hit in sorted(categories[cat], key=ranks.get):
                    if seen_cats[cat] >= minima[cat]:
                        break
                    if available(hit):
                        choose(hit)
            for s in sorted(QUOTAS, key=lambda st: (sum(len(by_cell[st, u]) for u in UNITS), st)):
                while by_stratum[s] < capacities[s]:
                    candidates = [i for u in UNITS for i in by_cell[s, u] if available(i)]
                    if not candidates:
                        break
                    choose(min(candidates, key=lambda i: (units[i.unit], ranks[i])))
            if len(selected) == total and all(seen_cats[c] >= minima[c] for c in CATEGORIES):
                order = random.Random(SEED)
                order.shuffle(selected)
                return selected, capacities, minima, attempt, slack
    raise RuntimeError("Could not satisfy sample constraints in the seeded candidate pools")


class WitnessMask(int):
    def __new__(cls, mask, events=()):
        value = super().__new__(cls, mask)
        value.events = events
        return value

    def __or__(self, other):
        return WitnessMask(int(self) | int(other),
                           tuple(dict.fromkeys((*self.events, *getattr(other, "events", ())))))

    def __ror__(self, other):
        return WitnessMask(int(other) | int(self),
                           tuple(dict.fromkeys((*getattr(other, "events", ()), *self.events))))

    @classmethod
    def add(cls, mask, event):
        return WitnessMask(int(mask), (*getattr(mask, "events", ()), event))


def instrument(wanted):
    """Attach one witness per recovered mask in memory, without editing the analyzer."""
    source = Path(ac_ast.__file__).read_text()
    edits = {
        'return guard_bits(origin, aliases) or OTHER':
            'return WitnessMask.add(guard_bits(origin, aliases) or OTHER,'
            ' ("guard", record["node"],'
            ' record["condition"], origin["id"], tuple(trail or ())))',
        'outgoing[fn_id].add((link["target"], mask))':
            'outgoing[fn_id].add((link["target"], WitnessMask.add(mask,'
            ' ("call", fn_id, uid, link["target"]))))',
        'return {incoming | tail for incoming in states\n                                    for tail in normal_exits[target]}':
            'return {incoming | WitnessMask.add(tail, ("normal_return", fn_id, expression["id"], target))'
            ' for incoming in states for tail in normal_exits[target]}',
        '                @lru_cache(maxsize=None)\n                def wrapped(index, states):':
            '                def wrapped(index, states):',
        '                wrapped.cache_clear()\n': '',
        'seen_sites[operation] |= mask_set(prior | mask)':
            '''merged = prior | mask
                        seen_sites[operation] |= mask_set(merged)
                        key = location[operation].replace("\\n", "")
                        if (key, operation) in wanted:
                            witness_key = key, phase, cid, entry, operation, int(merged)
                            events = getattr(merged, "events", ())
                            trace.setdefault(witness_key, (fn, events))
                            node_ids = {cid, entry, fn}
                            for event in events:
                                if event[0] == "guard":
                                    node_ids.update(event[1:4])
                                    node_ids.update(event[4])
                                else:
                                    node_ids.update(event[1:])
                            for node_id in node_ids:
                                n = by_id[node_id]
                                locators[key, node_id] = (location[node_id], n.get("src"),
                                                     n.get("name") or n.get("memberName"),
                                                     n.get("kind"), n["nodeType"])''',
    }
    for old, new in edits.items():
        if source.count(old) != 1:
            raise RuntimeError(f"Witness hook does not match the recorded analyzer: {old}")
        source = source.replace(old, new)
    instrumented = types.ModuleType("validation_observer")
    instrumented.__file__ = ac_ast.__file__
    instrumented.__dict__.update(WitnessMask=WitnessMask, trace={}, locators={}, wanted=wanted)
    exec(compile(source, ac_ast.__file__, "exec"), instrumented.__dict__)
    return instrumented


def diff_evidence(record, replayed):
    assert record["features"] == replayed["features"]
    for field in ("sites", "pairs", "frontiers", "unresolved_hierarchies"):
        first = sorted(json.dumps(r, sort_keys=True) for r in record[field])
        second = sorted(json.dumps(r, sort_keys=True) for r in replayed[field])
        if first != second:
            raise RuntimeError(f"Witness replay changed the archived {field} evidence")


def trace_batch(args):
    root, targets, rows, compilers, tokenize = args
    wanted = set()
    for hit in targets:
        key = hit.path.partition("/extracted_contracts/")[2] if hit.unit == "typed_unit" else hit.path
        wanted.add((key, hit.uid))
    observer = instrument(wanted)
    out = {}
    for path, mode, status, sha, compiler, blob in observer.direct_job(list(rows), root, compilers, tokenize):
        if not any(hit.path == path for hit in targets):
            continue
        previous = rows[path]
        if (mode, status, sha) != previous[:3]:
            raise RuntimeError(f"Witness replay changed the source, compiler mode or outcome: {path}")
        if json.loads(compiler) != json.loads(previous[3]):
            raise RuntimeError(f"Witness replay changed compiler provenance: {path}")
        current_record = json.loads(zlib.decompress(blob))
        diff_evidence(json.loads(zlib.decompress(previous[-1])), current_record)
        out[path] = current_record
    return targets, out, observer.trace, observer.locators


def load_replays(root, selected):
    groups = defaultdict(list)
    for hit in selected:
        prefix, sep, _ = hit.path.partition("/extracted_contracts/")
        groups[prefix if sep else hit.path].append(hit)
    compilations = ac_ast.compilers()
    tokenize = ac_ast.reference_constructs()
    with database() as db:
        for unit, hits in sorted(groups.items()):
            fields = "SELECT path,mode,status,sha256,compiler,evidence FROM ast_direct_files WHERE study=?"
            if "/extracted_contracts/" in hits[0].path:
                prefix = unit + "/extracted_contracts"
                records = db.execute(fields + " AND path>=? AND path<? ORDER BY path",
                                     (STUDY, prefix + "/", prefix + "0")).fetchall()
            else:
                records = db.execute(fields + " AND path=?", (STUDY, unit)).fetchall()
            yield root, hits, {row[0]: row[1:] for row in records}, compilations, tokenize


def sample_rows(root, selected):
    examples = {}
    with ThreadPoolExecutor(max_workers=4) as executor:
        for hits, records, traces, locators in executor.map(trace_batch, load_replays(root, selected)):
            for hit in hits:
                examples[hit.key] = (records[hit.path], traces, locators)
    blind, key_rows = [], []
    for order, hit in enumerate(selected, 1):
        item_id = f"S{order:03d}"
        unit, sep, site_file = hit.path.partition("/extracted_contracts/")
        if hit.unit == "file_fallback" or not sep:
            unit = site_file = hit.path
        start, length, _ = map(int, hit.span.split(":"))
        raw = (root / hit.path).read_bytes()
        line = 1 + sum(1 for _ in NEWLINE.finditer(raw, 0, start))
        blind.append((item_id, hit.path, "typed" if hit.unit == "typed_unit" else "file",
                      unit, site_file, start, length, line))
        record, traces, locators = examples[hit.key]
        cats = next(cats for uid, _, cats in record["sites"] if uid == hit.uid)
        pairs = []
        mask_by_phase = Counter()
        site_reasons = set()
        for phase, context, entry, uid, masks, reasons, pair_cats, entry_file in record["pairs"]:
            if uid != hit.uid:
                continue
            site_reasons.update(tuple(r) for r in reasons)
            mask_by_phase[phase] |= masks
            witnesses = []
            for mask in range(8):
                if not masks & (1 << mask):
                    continue
                end, events = traces[site_file, phase, context, entry, uid, mask]
                guards = [e for e in events if e[0] == "guard"]
                witnesses.append({
                    "mask": mask,
                    "site_scope": end,
                    "internal_call_chain": [e[1:] for e in events if e[0] == "call"],
                    "internal_normal_returns": [e[1:] for e in events if e[0] == "normal_return"],
                    "guard_node_ids": sorted({e[1] for e in guards}),
                    "guard_nodes": [{"node_id": e[1], "condition_id": e[2], "evidence_node_id": e[3],
                                     "predicate_call_ids": e[4]} for e in guards],
                    "event_sequence": events,
                })
            pairs.append({"phase": phase, "context_id": context, "entry_id": entry,
                          "entry_file": entry_file, "label": label(masks),
                          "categories": pair_cats, "incomplete": bool(reasons),
                          "frontiers": reasons, "witnesses": witnesses})
        used_ids = set()
        for p in pairs:
            used_ids.update((p["context_id"], p["entry_id"]))
            for w in p["witnesses"]:
                used_ids.add(w["site_scope"])
                for e in w["event_sequence"]:
                    used_ids.update(e[1:4])
                    if e[0] == "guard":
                        used_ids.update(e[4])
        masks = {phase: mask_by_phase[phase] for phase in PHASES}
        assert get_stratum(masks, bool(site_reasons)) == hit.stratum
        phase_labels = {phase: label(mask) for phase, mask in masks.items()}
        key_rows.append((item_id, hit.stratum, json.dumps(cats, sort_keys=True),
                         json.dumps(phase_labels, sort_keys=True), bool(site_reasons),
                         json.dumps(sorted(site_reasons)), json.dumps(pairs),
                         json.dumps({n: locators[site_file, n] for n in sorted(used_ids)})))
    return blind, key_rows


def table_rows(counts):
    categories = sorted({key[4] for key, result in counts if key[2] == "inventory"})
    for origin, mode, phase, category in (
        (origin, mode, phase, category)
        for origin in ("all", "openzeppelin_identified", "unidentified")
        for mode in ("combined", *UNITS)
        for phase in PHASES
        for category in categories
    ):
        row = [STUDY, origin, mode, phase, category,
               counts[(origin, mode, "inventory", "site", category), "total"]]
        for unit in ("site", "pair"):
            key = origin, mode, phase, unit, category
            g, m, u = (counts[key, name] for name in LABELS)
            total = g + m + u
            row.extend((total, g, m, u, counts[key, "incomplete"]))
            row.extend(round(100 * n / total, 6) if total else "" for n in (g, m, u, g+m))
        yield row


def write_csv(path, columns, rows, private=False):
    scratch = path.with_suffix(".tmp")
    with scratch.open("w", newline="", encoding="utf-8") as handle:
        if private:
            scratch.chmod(0o600)
        writer = csv.writer(handle)
        writer.writerow(columns)
        writer.writerows(rows)
    scratch.replace(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check-witnesses", action="store_true", help="check the requested study, then stop")
    parser.add_argument("--wait-pid", type=int, help="wait for the running analyzer before reading the completed study")
    parser.add_argument("--db", required=True, help="SQLite database written by ac_ast.py")
    parser.add_argument("--corpus", required=True, help="local copy of the Zellic corpus at the recorded revision")
    parser.add_argument("--table-only", action="store_true", help="write the inventory table and stop")
    args = parser.parse_args()
    global DB, CORPUS
    DB, CORPUS = args.db, args.corpus
    while True:
        try:
            with database() as db:
                status, config, cached = db.execute(GET_RUN, (STUDY,)).fetchone()
        except sqlite3.OperationalError as error:
            if "locked" not in str(error):
                raise
            time.sleep(20)
            continue
        if status == "complete":
            break
        if status != "running" or args.wait_pid is None:
            raise RuntimeError(f"Study {STUDY} has status {status}, cannot draw the sample")
        try:
            os.kill(args.wait_pid, 0)
        except ProcessLookupError:
            with database() as db:
                if db.execute(GET_RUN, (STUDY,)).fetchone()[0] != "complete":
                    raise RuntimeError("The analyzer stopped before completing the study") from None
        time.sleep(20)
    config, cached = json.loads(config), json.loads(cached)
    if config["script"] != ANALYZED_REVISION:
        raise RuntimeError("The database holds a different analyzer revision")
    root, pools, pop, counts, totals, checked = inventory(config, cached)
    print("Verified", sum(totals.values()), "manifest paths and content hashes and",
          checked, "pooled/stratified rows. Outcomes:", dict(totals), flush=True)
    if not args.check_witnesses:
        keys = ("n", "G", "M", "U", "incomplete", "G_pct", "M_pct", "U_pct", "GplusM_pct")
        write_csv(ROOT / "results" / "empirical" / "operation_inventory.csv",
                  ("study_id", "population", "mode", "phase", "category", "inventory_sites",
                   *(f"{unit}_{key}" for unit in ("site", "pair") for key in keys)),
                  table_rows(counts))
        print("Wrote results/empirical/operation_inventory.csv.", flush=True)
        if args.table_only:
            return
    selected, capacities, minima, attempt, slack = draw(pools, pop)
    blind, key = sample_rows(root, selected)
    assert len(blind) == len(key) == sum(capacities.values())
    if args.check_witnesses:
        return
    record = {
        "study": STUDY,
        "b4_study": STUDY,
        "frozen_reference_for_hashes": REFERENCE_STUDY,
        "seed": SEED,
        "analyzer_sha256": config["script"],
        "manifest_sha256": config["manifest"],
        "dataset_revision": config["revision"],
        "study_query": GET_RUN,
        "population_query": GET_FILES,
        "parameters": [STUDY],
        "stratum_rule": "No entry in either phase, else incomplete on any observed pair, else "
                        "runtime G/M/U. Constructor-only sites without a frontier are ineligible.",
        "target_stratum_sizes": QUOTAS,
        "available_and_drawn_by_stratum": {
            s: {u: {"population": pop[s,u,"*"], "drawn": sum(x.stratum == s and x.unit == u for x in selected)}
                for u in UNITS} for s in QUOTAS},
        "category_minimums": {
            cat: {"population": sum(pop[s,u,cat] for s in QUOTAS for u in UNITS),
                  "target": minima[cat], "drawn": sum(cat in x.categories for x in selected)} for cat in CATEGORIES},
        "ineligible_constructor_only": {u: pop["constructor_only_ineligible",u,"*"] for u in UNITS},
        "state_write_drawn": sum("state_write" in x.categories for x in selected),
        "drawn_by_mode": dict(Counter(x.unit for x in selected)),
        "selection_retry": attempt,
        "typed_file_balance_slack": slack,
        "reproducibility": "Seeded BLAKE2b ranks; lowest ranks from up to 160 candidates per "
                           "stratum × mode × category, max two per source in each pool. "
                           "Fill rare categories first, then fill strata with mode balance. "
                           "Final order is a separately seeded shuffle. The category and file "
                           "quotas make this a constrained draw, not a simple random sample.",
        "witness_scope": "One recovered witness per pair and distinct mask. "
                         "The key retains every persisted pair for the sampled sites, "
                         "but does not enumerate equivalent or cyclic paths.",
        "oz_rule": {"path_patterns": [p.pattern for p in OZ_PATTERNS],
                    "flattened_boundary": SOURCE_MARKER.pattern.decode()},
        "rows_verified": checked,
        "files_verified": sum(totals.values()),
        "file_outcomes": [[*k, v] for k, v in sorted(totals.items())],
    }
    record_path = VALIDATION / "sampling_record.json"
    with record_path.open("w", encoding="utf-8") as handle:
        json.dump(record, handle, indent=2)
        handle.write("\n")
    write_csv(VALIDATION / "sample_key.csv",
              ("item_id", "stratum", "categories_with_evidence_levels", "site_labels_by_phase", "coverage_incomplete",
               "coverage_reasons", "entry_site_pairs_with_witnesses", "node_locations"), key, private=True)
    write_csv(VALIDATION / "sample_blind.csv",
              ("item_id", "source_path", "unit_kind", "unit_id", "site_file", "byte_start", "byte_length", "line"), blind)
    print("Wrote", len(blind), "blind locations. Key written to empirical/validation/sample_key.csv.", flush=True)


if __name__ == "__main__":
    main()
