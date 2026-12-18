"""Export the aggregates behind the empirical section from the analysis database.

Input:  the SQLite database written by ac_ast.py (--direct-operations --full), study DIRECT_STUDY,
        and the earlier per-file regex replay (ast_files_v2, extractor REGEX_EXTRACTOR) for the
        comparison with the workshop study.
Output: results/empirical/*.csv (small files, committed), from which empirical/paper_tables.py
        builds the tables. Usage: python3 empirical/export_aggregates.py path/to/ac_ast_results.sqlite [study id]
"""
import collections, csv, json, os, sqlite3, sys, zlib

DIRECT_STUDY = 'deb02496fd06929bd4fa7f3b2575f9da8ded368dab76f02c4a34b88b4a6ba869'
REGEX_EXTRACTOR = 'dc42c09fce0b96cd6eb97349d4b7250fdbf6d91112aeb59bf4c03765d9e92a8b'
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'results', 'empirical')
KINDS = {'require': 'require', 'IfStatement': 'if', 'assert': 'assert', 'Conditional': 'ternary'}
FORMS = {'msg.sender': 'msg.sender', 'tx.origin': 'tx.origin', '_msgSender_name_only': '_msgSender'}
ABSTRACTIONS = {'oz_access_import': 'access-package import path', 'oz_base_name_only': 'matching direct base name',
                'oz_modifier_name_only': 'named AC modifier', 'ac_call_name_only': 'named AC call'}


def children(pattern):
    return [x[2] for x in pattern[1:] if isinstance(x, list) and len(x) == 3 and isinstance(x[2], list)]


def nodes(pattern):
    yield pattern
    for c in children(pattern):
        yield from nodes(c)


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


def has_boolean(p):
    return any((n[:2] == ['BinaryOperation', '&&'] or n[:2] == ['BinaryOperation', '||']
                or n[:2] == ['UnaryOperation', '!']) for n in nodes(p))


def write(name, rows):
    with open(os.path.join(OUT, name), 'w', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)


def main(db):
    os.makedirs(OUT, exist_ok=True)
    con = sqlite3.connect(f'file:{db}?mode=ro', uri=True)
    outcomes = collections.Counter()
    cond = collections.defaultdict(collections.Counter)
    sender_files = collections.Counter()
    abs_occ = collections.Counter(); abs_files = collections.Counter(); base_by_mode = collections.Counter()
    ok_by_mode = collections.Counter(); import_and_base = 0
    ast_sender = {}  # path -> (sha256, set of constructs with a direct sender equality)

    for path, mode, status, sha, ev in con.execute(
            'select path, mode, status, sha256, evidence from ast_direct_files where study=?', (DIRECT_STUDY,)):
        outcomes[(mode, status)] += 1
        if status != 'ok':
            continue
        ok_by_mode[mode] += 1
        f = json.loads(zlib.decompress(ev))['features']
        counts = f.get('counts', {})
        for k in ABSTRACTIONS:
            if counts.get(k):
                abs_occ[k] += counts[k]; abs_files[k] += 1
        if counts.get('oz_base_name_only'):
            base_by_mode[mode] += 1
        if counts.get('oz_access_import') and counts.get('oz_base_name_only'):
            import_and_base += 1
        seen = set()
        for c in f.get('conditions', []):
            k = KINDS.get(c['kind'])
            if k is None:
                continue
            s = cond[k]; s['all'] += 1
            forms = set(c.get('caller_forms') or [])
            for raw, name in FORMS.items():
                if raw in forms:
                    s[name] += 1
            # identity subset: a caller form other than msg.sig, or a local alias of msg.sender
            identity = bool(forms - {'msg.sig'}) or bool(c.get('local_sender_aliases'))
            if identity:
                s['identity_subset'] += 1
                if has_boolean(c['pattern']):
                    s['identity_with_boolean'] += 1
            if c.get('sender_equality'):
                s['sender_equality'] += 1; seen.add(k)
                other = root_sender_equality(c['pattern'])
                if other is None:
                    s['sender_equality_nested'] += 1
                elif other == ['Identifier', 'owner']:
                    s['sender_equality_root_owner'] += 1
        for k in seen:
            sender_files[k] += 1
        if seen & {'require', 'if', 'assert'}:
            sender_files['any_of_require_if_assert'] += 1
        ast_sender[path] = (sha, seen & {'require', 'if', 'assert'})

    write('file_outcomes.csv', [dict(mode=m, status=s, files=n) for (m, s), n in sorted(outcomes.items())])
    write('conditions.csv', [dict(construct=k, files_with_sender_equality=sender_files[k], **{
        x: cond[k][x] for x in ('all', 'identity_subset', 'msg.sender', 'tx.origin', '_msgSender', 'sender_equality',
                                'sender_equality_root_owner', 'sender_equality_nested', 'identity_with_boolean')})
        for k in KINDS.values()])
    rows = [dict(evidence=ABSTRACTIONS[k], occurrences=abs_occ[k], files=abs_files[k]) for k in ABSTRACTIONS]
    rows.append(dict(evidence='import and base name', occurrences='', files=import_and_base))
    for m in sorted(ok_by_mode):
        rows.append(dict(evidence=f'matching direct base name, {m} inputs', occurrences=ok_by_mode[m], files=base_by_mode[m]))
    write('abstractions.csv', rows)
    write('sender_files_any.csv', [dict(construct='any_of_require_if_assert', files=sender_files['any_of_require_if_assert'])])

    # comparison with the workshop regex (replay with the workshop implementation), paired on path and hash
    regex_occ = collections.Counter(); regex_files = collections.Counter(); full = collections.Counter()
    paired = collections.Counter()
    for path, sha, rx in con.execute(
            "select path, sha256, regex from ast_files_v2 where cohort='Zellic' and setup like ?",
            ('{"extractor_sha256": "' + REGEX_EXTRACTOR + '"%',)):
        s = (json.loads(rx) or {}).get('sender') if rx else None
        if s is None:
            continue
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
                ast_occurrences=cond[k]['sender_equality'] if k != 'any' else '',
                ast_files=sender_files[k] if k != 'any' else sender_files['any_of_require_if_assert'],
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
    if len(sys.argv) > 2 and sys.argv[2]:
        DIRECT_STUDY = sys.argv[2]
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'empirical', 'ac_ast_results.sqlite'))
