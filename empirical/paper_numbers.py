"""Tables and numbers of the empirical part of the paper (Sections 4.5 and 5, Appendix B) from results/empirical/*.csv
and empirical/validation/measures.csv. Output: results/paper_empirical.json."""
import collections, csv, json, os
from decimal import Decimal, ROUND_HALF_UP

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EMP = os.path.join(ROOT, 'results', 'empirical')
OPS = {'upgrade': 'Upgrade', 'unpause': 'Unpause', 'ownership': 'Ownership', 'pause': 'Pause', 'selfdestruct_name_only': 'selfdestruct',
       'role_management_name_only': 'Role management', 'mint': 'Mint', 'delegatecall': 'delegatecall', 'burn': 'Burn',
       'state_write': 'State write', 'transfer_or_send_name_only': 'transfer/send', 'call_with_value_option': 'Call with value'}


def read(name): return list(csv.DictReader(open(os.path.join(EMP, name))))
def n(x): return f'{int(x):,}'
def pct(a, b, digits=2): return str((Decimal(100 * int(a)) / Decimal(int(b))).quantize(Decimal(1).scaleb(-digits), ROUND_HALF_UP))


T, X = {}, {}  # tables {label: [rows]}, numbers quoted in the text {name: value}

# ---- files ----
files = {(r['mode'], r['status']): int(r['files']) for r in read('file_outcomes.csv')}
ok = sum(v for (_, s), v in files.items() if s == 'ok'); total = sum(files.values())
X.update({'files': n(total), 'analyzed files': n(ok), 'analyzed files (%)': pct(ok, total),
          'typed units': n(files['typed_unit', 'ok']), 'file fallback': n(files['file_fallback', 'ok'])})

# ---- sender equalities, comparison with the workshop study ----
cmp_ = {r['construct']: r for r in read('sender_comparison.csv')}; both = {r['outcome']: r['files'] for r in read('sender_comparison_files.csv')}
cond = {r['construct']: r for r in read('conditions.csv')}; req = cond['require']
X.update({'AST sender equality, files': n(cmp_['any']['ast_files']), 'AST sender equality, files (%)': pct(cmp_['any']['ast_files'], ok),
          'regex sender equality, files': n(cmp_['any']['regex_files']), 'both': n(both['both']), 'neither': n(both['neither']),
          'only AST': n(both['ast_only']), 'only regex': both['regex_only'], 'workshop files': n(cmp_['any']['full_manifest_regex_files']),
          'workshop files (%)': pct(cmp_['any']['full_manifest_regex_files'], total),
          'workshop require matches': n(cmp_['require']['full_manifest_regex_occurrences']),
          'require with sender equality': n(req['sender_equality']), 'compared with owner': n(req['sender_equality_root_owner']),
          'compared with owner (%)': pct(req['sender_equality_root_owner'], req['sender_equality'], 1),
          'require with _msgSender': n(req['_msgSender']), 'require with msg.sender': n(req['msg.sender'])})

# ---- form of the caller-dependent conditions ----
S = collections.defaultdict(collections.Counter)
for r in read('condition_shapes.csv'): S[r['group']][r['name']] += int(r['count'])
C = S['conditions']; every = sum(C.values()); F = S['files']
T['tab:predicate-forms'] = [[k, n(v), pct(v, every, 1)] for g in ('caller expression', 'location') for k, v in S[g].items()]
T['tab:guard-shapes'] = [[k, n(v), pct(v, every, 1), n(F[k])] for k, v in C.items()]
joined = {int(k): v for k, v in S['joined terms'].items()}; compound = sum(joined.values())
X.update({'conditions': n(every), 'files with a condition': n(F['any']), 'compound (%)': pct(compound, every, 1),
          'terms per compound': str((Decimal(sum(k * v for k, v in joined.items())) / compound).quantize(Decimal('0.01'), ROUND_HALF_UP)),
          'two terms (%)': pct(joined[2], compound, 1), 'three terms (%)': pct(joined[3], compound, 1),
          'four or more (%)': pct(compound - joined[2] - joined[3], compound, 1), 'two variables (%)': pct(sum(S['two variables'].values()), compound, 1)})

# ---- conventional abstractions and OpenZeppelin contracts ----
A = {r['evidence']: r for r in read('abstractions.csv')}
T['tab:opz-ac-imports'] = [[label, n(A[k]['files']), pct(A[k]['files'], ok, 1)] for k, label in (
    ('access-package import path', 'Import'), ('matching direct base name', 'Base'), ('named AC modifier', 'Modifier'),
    ('named AC call', 'Call'), ('import and base name', 'Both'))]
for m, label in (('file_fallback', 'base names, file fallback (%)'), ('typed_unit', 'base names, typed units (%)')):
    r = A[f'matching direct base name, {m} inputs']; X[label] = pct(r['files'], r['occurrences'], 1)
T['tab:oz-contracts'] = [[k, n(v), n(S['imported'][k])] for k, v in S['extended'].items()]

# ---- operations ----
agg = {tuple(r[k] for k in ('mode', 'phase', 'unit', 'category', 'evidence', 'policy')): {k: int(r[k]) for k in list(r)[6:]} for r in read('operation_aggregates.csv')}
def a(op, phase, unit, mode='combined', evidence='all_evidence', policy='all'): return agg[mode, phase, unit, op, evidence, policy]
def g(d, digits=2): return pct(d['guarded_only'], d['total'], digits)
oz = {(r['population'], r['category']): r for r in read('operation_inventory.csv') if (r['mode'], r['phase']) == ('combined', 'runtime')}
T['tab:operation-inventory'], T['tab:robustness'], T['fig:operation-guards'] = [], [], []
for op, label in OPS.items():
    inv, site, pair, cons = a(op, 'inventory', 'site'), a(op, 'runtime', 'site'), a(op, 'runtime', 'pair'), a(op, 'constructor', 'pair')
    gmu = lambda d, digits: [pct(d[k], d['total'], digits) for k in ('guarded_only', 'mixed', 'without_only')]
    T['tab:operation-inventory'].append([label, n(pair['total']), *gmu(pair, 1), n(inv['total']), n(site['total']), *gmu(site, 2)])
    T['fig:operation-guards'].append([label, *gmu(pair, 1)])
    star = lambda d, x: x + ('*' if d < 50 else '')
    o, u = oz['openzeppelin_identified', op], oz['unidentified', op]
    T['tab:robustness'].append([label, star(int(o['pair_n']), pct(o['pair_G'], o['pair_n'])), star(int(u['pair_n']), pct(u['pair_G'], u['pair_n'])),
                                g(a(op, 'runtime', 'pair', 'typed_unit')), g(a(op, 'runtime', 'pair', 'file_fallback')), star(cons['total'], g(cons))])
    if op in ('ownership', 'pause', 'unpause'):
        for ev, name in (('resolved', 'resolved'), ('name', 'matched by name')): X[f'{label}, {name}, G (%)'] = g(a(op, 'runtime', 'pair', evidence=ev))
    X[f'{label}, G without zero-address and origin checks (%)'] = g(a(op, 'runtime', 'pair', policy='other')); X[f'{label}, G (%)'] = g(pair)
own = {ev: a('ownership', 'runtime', 'pair', evidence=ev) for ev in ('resolved', 'name')}
X.update({f'Ownership, {ev} pairs': f"{n(d['guarded_only'])} of {n(d['total'])}" for ev, d in own.items()})
d = a('delegatecall', 'runtime', 'site'); X['delegatecall sites reached at runtime (%)'] = pct(d['total'], a('delegatecall', 'inventory', 'site')['total'], 0)
d = a('call_with_value_option', 'runtime', 'pair'); X['Call with value, G+M (%)'] = pct(d['guarded_only'] + d['mixed'], d['total'], 0)
inc = {op: a(op, 'runtime', 'pair') for op in OPS}; X['Call with value, incomplete (%)'] = pct(inc['call_with_value_option']['incomplete'], inc['call_with_value_option']['total'])
X['largest incomplete share of the other operations (%)'] = max((pct(d['incomplete'], d['total']) for op, d in inc.items() if op != 'call_with_value_option'), key=float)
for op in ('mint', 'state_write'):
    d = a(op, 'constructor', 'pair'); X[f'{OPS[op]}, incomplete in constructors (%)'] = pct(d['incomplete'], d['total'])

# ---- blind validation of the analyzer ----
V = {(r['stratum'], r['measure'], r['scope']): r for r in csv.DictReader(open(os.path.join(ROOT, 'empirical', 'validation', 'measures.csv')))} 
for name, key in (('validation, site classification', ('site_label_agreement_D', 'runtime')), ('validation, guard evidence', ('guard_agreement_D', '')),
                  ('validation, operation confirmed', ('operation_precision_S', '')), ('validation, semantic gap', ('semantic_gap', 'runtime'))):
    r = V['TOTAL', *key]; X[name] = f"{r['numerator']} of {r['denominator']}"

json.dump({'tables': T, 'text': X}, open(os.path.join(ROOT, 'results', 'paper_empirical.json'), 'w'), indent=1, ensure_ascii=False)
print(sum(map(len, T.values())), 'table rows and', len(X), 'numbers -> results/paper_empirical.json')
