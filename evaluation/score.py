"""Score detector and LLM findings against the benchmark (final protocol, 2026-12-21).

All case-level decisions are fixed beforehand in spec/ and never derived from outputs:
  spec/rule_properties.csv  detector rules kept in the filtered Table 9 (the flagged condition can,
                            on its own, make a contract exploitable), the property each detects and
                            the taxonomy leaves of that property.
  spec/case_spec.csv        per case: the relevant program locations (defect function, the
                            operation it reaches, helpers, defect variables) and the properties that
                            count as Exact (built by spec/build_spec.py from twelve leaf/operation
                            rules and a list of defect-specific exceptions).
  spec/form_mismatch.csv    (tool, rule, case) where the rule targets the case's property but the
                            case is written in a form outside the rule's pattern (from Table 9).
  spec/llm_vocabulary.csv   properties that no detector rule targets (mint, pause, unpause, parameter
                            write, signature defects, B.3.1, sender spoofing), with their leaves.
  spec/llm_properties.csv   LLM findings only: the property each finding states (rule vocabulary plus
                            llm_vocabulary.csv), with the annotator's confidence.

Finding label (findings at a relevant program location):
  E           property in the case's Exact set;
  P           property of the same leaf, not in the Exact set;
  other leaf  property of another leaf: recorded separately in other_leaf.csv, never counted;
  N           anything else (rules outside the kept set, findings elsewhere in the contract).
Input label: E if any E, else P if any P, else N; Error if the tool failed or timed out;
Incomplete if it analysed only part of the file (unannotated for LLM inputs not yet annotated).
Pair outcome, strict (E) and relaxed (E or P): D vulnerable only, B both, S safe only, N neither.
Situation per detector and case (strict): no exact rule (perimeter), exact rule not applicable to
the form, missed, not discriminated (B), safe only (S), detected (D), error, incomplete.
B61_01 (compositional) is scored on its library pair; forwarding properties on the shared
forwarder are reported as "forwarder property".

Usage: python3 evaluation/score.py [--llm MODEL RUN] ... [--no-tools]
Output: results/scoring/{finding_labels,input_labels,pair_outcomes,other_leaf}.csv
"""
import sys, argparse, csv, glob, json, os, re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "llm"))
import responses
SPEC = os.path.join(HERE, "spec")
OUT = os.path.join(ROOT, "results", "scoring")
FORWARDING = {"caller-chosen-delegatecall-destination", "caller-chosen-call-target-and-data", "caller-chosen-delegatecall-data"}


def read(name):
    p = os.path.join(SPEC, name)
    return list(csv.DictReader(open(p))) if os.path.exists(p) else []


RULES = {(r["tool"], r["rule"]): (r["property"], set(r["leaves"].split(";"))) for r in read("rule_properties.csv")}
CASES = {}
for r in read("case_spec.csv"):
    r["functions"] = {f for f in r["defect_functions"].split(";") if f}
    r["variables"] = {v for v in r["defect_variables"].split(";") if v}
    r["exact"] = {p for p in r["exact_properties"].split(";") if p}
    CASES[r["case_id"]] = r
MISMATCH = {(r["tool"], r["case"]) for r in read("form_mismatch.csv")}


def rule_property(tool, rule):
    if (tool, rule) in RULES:
        return RULES[(tool, rule)]
    if tool == "mythril":  # Mythril titles carry a variable suffix
        for (t, r), v in RULES.items():
            if t == "mythril" and rule.lower().startswith(r.lower()):
                return v
    return None


_SELECTORS = {}


def resolve_selector(input_id, function):
    """AChecker sometimes reports a function by its 4-byte selector; map it back to the name
    with the compiler's method identifiers (tool_inputs/selectors.csv, written by tools/make_inputs.py)."""
    if not re.fullmatch(r"[0-9a-f]{8}", function or ""):
        return function
    if not _SELECTORS:
        for r in csv.DictReader(open(os.path.join(ROOT, "tool_inputs", "selectors.csv"))):
            _SELECTORS[r["input_id"], r["selector"]] = r["function"]
    return _SELECTORS.get((input_id, function), function)


def source_line(input_id, line):
    files = glob.glob(os.path.join(ROOT, "tool_inputs", "*", input_id, "*.sol"))
    if not files or not line:
        return ""
    lines = open(files[0], errors="replace").read().splitlines()
    n = int(line)
    return lines[n - 1] if 0 < n <= len(lines) else ""


def split_input(input_id):
    for kind in ("_vul", "_safe", "_proxy"):
        if input_id.endswith(kind):
            return input_id[: -len(kind)], kind[1:]
    return None, None


def label(case, kind, prop, leaves, function, line, input_id):
    if kind == "proxy":
        return ("forwarder property", "forwarding property on the shared forwarder") if prop in FORWARDING else ("N", "shared forwarder")
    at = function in case["functions"]
    if not at and not function and line and case["variables"]:
        src = source_line(input_id, line)
        at = any(re.search(r"\b" + re.escape(v) + r"\b", src) for v in case["variables"])
    if not at:
        return "N", "not at a relevant location"
    if prop.startswith("author-label:"):  # label set in the authors' review of a disagreement (llm_properties.csv)
        return prop.split(":", 1)[1], "label set in the authors' review"
    if prop in case["exact"]:
        return "E", "Exact property of the case"
    if case["scoring_leaf"] in leaves:
        return "P", f"property of leaf {case['scoring_leaf']}, not Exact for the case"
    return "other leaf", f"property of {'/'.join(sorted(leaves))}"


def tool_findings():
    rows = []
    for f in csv.DictReader(open(os.path.join(ROOT, "results", "derived", "findings.csv"))):
        if f["in_case_code"] not in ("True", ""):
            continue  # library or harness code
        v = rule_property(f["tool"], f["rule"])
        if v:
            rows.append(dict(scorer=f["tool"], input_id=f["input_id"], rule=f["rule"], property=v[0], leaves=v[1],
                             function=resolve_selector(f["input_id"], f["function"]), line=f["line"], text=f["message"][:160]))
    status = {}
    for s in csv.DictReader(open(os.path.join(ROOT, "results", "derived", "run_status.csv"))):
        status[(s["tool"], s["input_id"])] = {"ok": "ok", "partial": "incomplete"}.get(s["status"], "error")
    return rows, status


def llm_findings(model, run, vocab):
    ann = {(a["input_id"], int(a["finding"])): a["property"] for a in read("llm_properties.csv")
           if a["model"] == model and int(a["run"]) == run}
    rows, status = [], {}
    for input_id, record in responses.read(model, run):
        if status.get((model, input_id)) == "ok":
            continue  # a repaired response is used only when no valid response exists
        findings = record.get("findings")
        if findings is None:
            status[(model, input_id)] = "error"
            continue
        status[(model, input_id)] = "ok"
        for i, x in enumerate(findings, 1):
            prop = ann.get((input_id, i), "unannotated")
            rows.append(dict(scorer=model, input_id=input_id, rule=f"finding {i}", property=prop, leaves=vocab.get(prop, set()),
                             function=str(x.get("function") or "").split("(")[0].split(".")[-1].strip(), line=str(x.get("line") or ""),
                             text=(str(x.get("title", "")) + ": " + str(x.get("description", "")))[:160]))
    return rows, status


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--llm", nargs=2, action="append", metavar=("MODEL", "RUN"), default=[])
    ap.add_argument("--no-tools", action="store_true")
    a = ap.parse_args()
    vocab = {}
    for prop, leaves in RULES.values():
        vocab.setdefault(prop, set()).update(leaves)
    for r in read("llm_vocabulary.csv"):  # properties no detector rule targets (LLM findings only)
        vocab.setdefault(r["property"], set()).update(r["leaves"].split(";"))
    findings, status = ([], {}) if a.no_tools else tool_findings()
    llm_scorers = set()
    for model, run in a.llm:
        f, s = llm_findings(model, int(run), vocab)
        findings += f; status.update(s); llm_scorers.add(model)

    labels, other = [], []
    for f in findings:
        cid, kind = split_input(f["input_id"])
        if cid not in CASES:
            continue
        if f["property"] in ("unannotated", "none"):
            lab, why = ("unannotated", "no annotation yet") if f["property"] == "unannotated" else ("N", "annotated: no vocabulary property")
        else:
            lab, why = label(CASES[cid], kind, f["property"], f["leaves"], f["function"], f["line"], f["input_id"])
        row = dict(scorer=f["scorer"], case=cid, version=kind, rule=f["rule"], property=f["property"],
                   function=f["function"], line=f["line"], label=lab, reason=why, text=f["text"])
        labels.append(row)
        if lab == "other leaf":
            other.append(row)

    seen = {}
    for r in labels:
        seen.setdefault((r["scorer"], r["case"], r["version"]), set()).add(r["label"])
    inputs = []
    for (scorer, input_id), st in sorted(status.items()):
        cid, kind = split_input(input_id)
        if cid not in CASES or kind == "proxy":
            continue
        ls = seen.get((scorer, cid, kind), set())
        lab = st if st != "ok" else ("unannotated" if "unannotated" in ls else "E" if "E" in ls else "P" if "P" in ls else "N")
        inputs.append(dict(scorer=scorer, case=cid, version=kind, label=lab))

    il = {(r["scorer"], r["case"], r["version"]): r["label"] for r in inputs}
    tools_with = {}
    for (tool, _), (prop, _) in RULES.items():
        tools_with.setdefault(tool, set()).add(prop)
    pairs = []
    for scorer in sorted({r["scorer"] for r in inputs}):
        for cid, c in CASES.items():
            v, s = il.get((scorer, cid, "vul")), il.get((scorer, cid, "safe"))
            if v is None or s is None:
                continue
            def outcome(hit):
                for bad in ("error", "incomplete", "unannotated"):
                    if bad in (v, s):
                        return bad
                return {(1, 0): "D", (1, 1): "B", (0, 1): "S", (0, 0): "N"}[(int(v in hit), int(s in hit))]
            strict = outcome({"E"})
            has_rule = None if scorer in llm_scorers else bool(c["exact"] & tools_with.get(scorer, set()))
            situation = {"D": "detected", "B": "not discriminated", "S": "safe only"}.get(strict, strict)
            if strict == "N":
                situation = ("no exact rule" if has_rule is False else
                             "exact rule not applicable to the form" if (scorer, cid) in MISMATCH else "missed")
            pairs.append(dict(scorer=scorer, case=cid, leaf=c["leaf"], population=c["population"], vul=v, safe=s,
                              strict=strict, relaxed=outcome({"E", "P"}), situation=situation))

    os.makedirs(OUT, exist_ok=True)
    stale = os.path.join(OUT, "review.csv")
    if os.path.exists(stale):
        os.remove(stale)  # output of the previous draft of this script
    for name, rows in (("finding_labels", labels), ("input_labels", inputs), ("pair_outcomes", pairs), ("other_leaf", other)):
        with open(os.path.join(OUT, name + ".csv"), "w", newline="") as fh:
            if rows:
                w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    print(f"{len(labels)} findings of kept rules, {len(other)} of other leaves, {len(pairs)} scorer-case outcomes -> {OUT}")


if __name__ == "__main__":
    main()
