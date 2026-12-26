"""Export the aggregates behind the empirical section from the analysis database.

Input:  the SQLite database written by ac_ast.py (--direct-operations --full), study DIRECT_STUDY,
        and the earlier per-file regex replay (ast_files_v2, extractor REGEX_EXTRACTOR) for the
        comparison with the workshop study.
Output: results/empirical/*.csv (small files, committed), read by empirical/paper_numbers.py.
Usage: python3 empirical/export_aggregates.py path/to/ac_ast_results.sqlite
"""
import collections, csv, json, os, sqlite3, sys, zlib
from multiprocessing import Pool

DIRECT_STUDY = 'a8827e47de2976839549f8a5b9cb1b22130bebfff38928bfca9e5265013f416f'
REGEX_EXTRACTOR = 'dc42c09fce0b96cd6eb97349d4b7250fdbf6d91112aeb59bf4c03765d9e92a8b'
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'results', 'empirical')
# The workshop script reads files in text mode, which turns a lone carriage return into a newline; the stored replay
# decoded the bytes and missed the one match that depends on it.
NEWLINE_CORRECTION = {'organized_contracts/00/005656fc7cdd69cd71f422455b91f3b55ca29c4a60b6a0328f59e0a6c34ceff2/'
                      'extracted_contracts/contracts/EyesClub.sol': {'requiresender': 1}}
KINDS = {'require': 'require', 'IfStatement': 'if', 'assert': 'assert', 'Conditional': 'ternary'}
FORMS = {'msg.sender': 'msg.sender', 'tx.origin': 'tx.origin', '_msgSender_name_only': '_msgSender'}
ABSTRACTIONS = {'oz_access_import': 'access-package import path', 'oz_base_name_only': 'matching direct base name',
                'oz_modifier_name_only': 'named AC modifier', 'ac_call_name_only': 'named AC call'}


def children(pattern):
    return [x[2] for x in pattern[1:] if isinstance(x, list) and len(x) == 3 and isinstance(x[2], list)]


def root_sender_equality(p):
    """Root is `==` with msg.sender as a direct operand; returns the other operand or None."""
    if p[:2] != ['BinaryOperation', '=='] or len(children(p)) != 2:
        return None
    a, b = children(p)
    if a == ['msg.sender']:
        return b
    if b == ['msg.sender']:
        return a
    return None


def write(name, rows):
    with open(os.path.join(OUT, name), 'w', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)


def scan(job):
    """Count the conditions and abstractions of a block of files."""
    db, paths = job
    con = sqlite3.connect(f'file:{db}?mode=ro', uri=True)
    cond, files, sender = collections.Counter(), collections.Counter(), {}
    for path in paths:
        mode, status, sha, ev = con.execute('select mode, status, sha256, evidence from ast_direct_files where study=? and path=?',
                                            (DIRECT_STUDY, path)).fetchone()
        files['outcome', mode, status] += 1
        if status != 'ok':
            continue
        f = json.loads(zlib.decompress(ev))['features']
        counts = f.get('counts', {})
        for k in ABSTRACTIONS:
            if counts.get(k):
                files['occurrences', k] += counts[k]; files['files', k] += 1
        if counts.get('oz_base_name_only'):
            files['base', mode] += 1
            files['import and base',] += bool(counts.get('oz_access_import'))
        seen = set()
        for c in f.get('conditions', []):
            k = KINDS.get(c['kind'])
            if k is None:
                continue
            cond[k, 'all'] += 1
            for raw, name in FORMS.items():
                cond[k, name] += raw in (c.get('caller_forms') or [])
            if c.get('sender_equality'):
                cond[k, 'sender_equality'] += 1; seen.add(k)
                cond[k, 'sender_equality_root_owner'] += root_sender_equality(c['pattern']) == ['Identifier', 'owner']
        for k in seen:
            files['sender', k] += 1
        sender[path] = (sha, seen & {'require', 'if', 'assert'})
        files['sender', 'any'] += bool(sender[path][1])
    return cond, files, sender


def main(db):
    os.makedirs(OUT, exist_ok=True)
    con = sqlite3.connect(f'file:{db}?mode=ro', uri=True)
    paths = [r[0] for r in con.execute('select path from ast_direct_files where study=?', (DIRECT_STUDY,))]
    cond, files, ast_sender = collections.Counter(), collections.Counter(), {}  # path -> (sha256, constructs with a sender equality)
    with Pool(6) as pool:
        for c, f, s in pool.imap_unordered(scan, [(db, paths[i:i + 500]) for i in range(0, len(paths), 500)]):
            cond.update(c); files.update(f); ast_sender.update(s)

    outcomes = sorted((k[1], k[2], n) for k, n in files.items() if k[0] == 'outcome')
    write('file_outcomes.csv', [dict(mode=m, status=s, files=n) for m, s, n in outcomes])
    write('conditions.csv', [dict(construct=k, files_with_sender_equality=files['sender', k], **{
        x: cond[k, x] for x in ('all', 'msg.sender', 'tx.origin', '_msgSender', 'sender_equality', 'sender_equality_root_owner')})
        for k in KINDS.values()])
    rows = [dict(evidence=ABSTRACTIONS[k], occurrences=files['occurrences', k], files=files['files', k]) for k in ABSTRACTIONS]
    rows.append(dict(evidence='import and base name', occurrences='', files=files['import and base',]))
    for m, s, n in outcomes:
        if s == 'ok':
            rows.append(dict(evidence=f'matching direct base name, {m} inputs', occurrences=n, files=files['base', m]))
    write('abstractions.csv', rows)

    # comparison with the workshop regex (replay with the workshop implementation), paired on path and hash
    regex_occ = collections.Counter(); regex_files = collections.Counter(); full = collections.Counter()
    paired = collections.Counter()
    for path, sha, rx in con.execute(
            "select path, sha256, regex from ast_files_v2 where cohort='Zellic' and setup like ?",
            ('{"extractor_sha256": "' + REGEX_EXTRACTOR + '"%',)):
        s = (json.loads(rx) or {}).get('sender') if rx else None
        if s is None:
            continue
        s = {**s, **NEWLINE_CORRECTION.get(path, {})}
        hits = {k for k, col in (('require', 'requiresender'), ('if', 'ifsender'), ('assert', 'assertsender')) if s.get(col)}
        for k, col in (('require', 'requiresender'), ('if', 'ifsender'), ('assert', 'assertsender')):
            full[(k, 'occurrences')] += s.get(col, 0); full[(k, 'files')] += bool(s.get(col))
        full[('any', 'files')] += bool(hits)
        a = ast_sender.get(path)
        if a is None or a[0] != sha:
            continue
        paired['files'] += 1
        for k, col in (('require', 'requiresender'), ('if', 'ifsender'), ('assert', 'assertsender')):
            regex_occ[k] += s.get(col, 0); regex_files[k] += bool(s.get(col))
        regex_files['any'] += bool(hits)
        paired[('both' if hits and a[1] else 'ast_only' if a[1] else 'regex_only' if hits else 'neither')] += 1
    write('sender_comparison.csv',
          [dict(construct=k, regex_occurrences=regex_occ.get(k, ''), regex_files=regex_files[k],
                ast_occurrences=cond[k, 'sender_equality'] if k != 'any' else '', ast_files=files['sender', k],
                full_manifest_regex_occurrences=full.get((k, 'occurrences'), ''), full_manifest_regex_files=full[(k, 'files')])
           for k in ('require', 'if', 'assert', 'any')])
    write('sender_comparison_files.csv', [dict(outcome=k, files=paired[k]) for k in ('files', 'both', 'neither', 'ast_only', 'regex_only')])

    # operation aggregates stored in the run summary (one row per mode, phase, unit, category, evidence level, policy)
    summary = json.loads(con.execute('select summary from ast_direct_runs where study=?', (DIRECT_STUDY,)).fetchone()[0])
    keys = ('total', 'guarded_only', 'mixed', 'without_only', 'no_entry', 'incomplete', 'zero_observed', 'origin_observed')
    write('operation_aggregates.csv', [dict(mode=a[0], phase=a[1], unit=a[2], category=a[3], evidence=a[4], policy=a[5],
                                            **{k: a[6].get(k, 0) for k in keys}) for a in summary['aggregates']])
    print('exported to', os.path.relpath(OUT, ROOT))


if __name__ == '__main__':
    main(sys.argv[1])
