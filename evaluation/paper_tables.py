"""Generate the detection tables and numbers reported in the paper.

Inputs:  benchmark/manifest.csv, results/derived/{pairs,files,correspondence,run_status}.csv,
         evaluation/smartbugs_dasp2_rules.csv, results/empirical/guard_evidence_by_operation.csv
Outputs: results/tables/mechanism_detection.tex   (Table: paired discrimination by leaf)
         results/tables/missing_guards_operation.tex (Table: B.1.1 by operation)
         results/numbers.json                      (every other number quoted in the text)

Primary evaluation: pairs with `in_primary_evaluation = yes` in the manifest; for each tool,
only pairs whose two inputs were analysed completely. E = exact correspondence,
E+P = exact or partial correspondence.
"""
import collections, csv, json, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DER = os.path.join(ROOT, 'results', 'derived')
TAB = os.path.join(ROOT, 'results', 'tables')
os.makedirs(TAB, exist_ok=True)

TOOLS = ['slither', 'mythril', 'aderyn', 'semgrep', 'solhint', 'smartcheck', 'wake', 'somo', 'achecker']
NAMES = dict(slither='Slither', mythril='Mythril', aderyn='Aderyn', semgrep='Semgrep', solhint='Solhint',
             smartcheck='SmartCheck', wake='Wake', somo='SoMo', achecker='AChecker')
LEAVES = ['B.1.1', 'B.1.2', 'B.2.1', 'B.2.2', 'B.3.1', 'B.3.2', 'B.4.1', 'B.4.2', 'B.4.3', 'B.4.4',
          'B.5', 'B.6.1', 'B.6.2', 'B.6.3', 'B.7']
OPS = [('ownership', 'Ownership'), ('unpause', 'Unpause'), ('pause', 'Pause'),
       ('selfdestruct', 'Contract destruction'), ('role management', 'Role management'),
       ('mint', 'Mint'), ('upgrade', 'Upgrade'), ('burn', 'Burn'), ('state write', 'State write'),
       ('transfer/send', 'Transfer/send'), ('call with value', 'Call with value')]


def rows(name):
    return list(csv.DictReader(open(os.path.join(DER, name))))


manifest = {m['case_id']: m for m in csv.DictReader(open(os.path.join(ROOT, 'benchmark', 'manifest.csv')))}
included = sorted(c for c, m in manifest.items() if m['in_primary_evaluation'] == 'yes')
pairs = [p for p in rows('pairs.csv') if p['case'] in included and p['tool'] in TOOLS]
primary = [p for p in pairs if p['primary'] == 'yes']

n = collections.Counter(); e = collections.Counter(); ep = collections.Counter()
by_e = collections.defaultdict(set); by_ep = collections.defaultdict(set)
for p in primary:
    k = (p['tool'], p['leaf'])
    n[k] += 1
    if p['strict'] == 'D':
        e[k] += 1; by_e[p['case']].add(p['tool'])
    if p['relaxed'] == 'D':
        ep[k] += 1; by_ep[p['case']].add(p['tool'])
assert all(by_e[c] <= by_ep[c] for c in included), 'E-distinguished pairs must be E+P-distinguished'
dist_e = sum(1 for c in included if by_e[c]); dist_ep = sum(1 for c in included if by_ep[c])

# ---- Table: paired discrimination by leaf --------------------------------------------
def cell(t, leaf):
    k = (t, leaf)
    return '--' if n[k] == 0 else f'{e[k]}/{ep[k]}/{n[k]}'

per_leaf = collections.Counter(manifest[c]['leaf'] for c in included)
tex = [r'''\begin{table*}[t]
\centering
\caption{Paired discrimination by vulnerability type. Each cell reports pairs distinguished with exact correspondence (E), pairs distinguished with exact or partial correspondence (E+P), and completely analyzed pairs. A dash denotes no complete analysis. The last two columns count pairs distinguished by at least one tool.}
\label{tab:mechanism-detection}
\small
\setlength{\tabcolsep}{2.5pt}
\renewcommand{\arraystretch}{1.15}
\begin{tabular*}{\textwidth}{@{\extracolsep{\fill}}l r ccccccccc cc@{}}
\toprule
Leaf & Pairs & ''' + ' & '.join(NAMES[t] for t in TOOLS) + r''' & $\geq$1 (E) & $\geq$1 (E+P) \\
\midrule''']
for leaf in LEAVES:
    lc = [c for c in included if manifest[c]['leaf'] == leaf]
    tex.append(f"{leaf} & {per_leaf[leaf]} & " + ' & '.join(cell(t, leaf) for t in TOOLS)
               + f" & {sum(1 for c in lc if by_e[c])} & {sum(1 for c in lc if by_ep[c])} \\\\")
tot = {t: (sum(e[(t, l)] for l in LEAVES), sum(ep[(t, l)] for l in LEAVES), sum(n[(t, l)] for l in LEAVES)) for t in TOOLS}
tex += [r'\midrule', f"Total & {len(included)} & " + ' & '.join('%d/%d/%d' % tot[t] for t in TOOLS)
        + f" & {dist_e} & {dist_ep} \\\\", r'\bottomrule', r'\end{tabular*}', r'\end{table*}']
open(os.path.join(TAB, 'mechanism_detection.tex'), 'w').write('\n'.join(tex) + '\n')

# ---- Table: missing guards (B.1.1) by operation --------------------------------------
ge_path = os.path.join(ROOT, 'results', 'empirical', 'guard_evidence_by_operation.csv')
guard_evidence = ({r['operation']: r['runtime_pairs_guarded_pct'] for r in csv.DictReader(open(ge_path))}
                  if os.path.exists(ge_path) else {})
b11 = [c for c in included if manifest[c]['leaf'] == 'B.1.1']
tex = [r'''\begin{table*}[t]
\centering
\caption{Missing authorization guards (B.1.1) by operation. Guard evidence is the fraction of runtime entry--site pairs with evidence on every observed chain in the empirical corpus; discrimination counts pairs distinguished by at least one completely analyzing tool, with exact (E) and with exact or partial (E+P) correspondence.}
\label{tab:missing-guards-operation}
\small
\setlength{\tabcolsep}{5pt}
\renewcommand{\arraystretch}{1.15}
\begin{tabular*}{\textwidth}{@{\extracolsep{\fill}}l r r r r l@{}}
\toprule
Operation & Guard evidence (\%) & Pairs & E & E+P & Tools (E) \\
\midrule''']
b11_e = b11_ep = 0
for op, label in OPS:
    oc = [c for c in b11 if manifest[c]['operation'] == op]
    oe = sum(1 for c in oc if by_e[c]); oep = sum(1 for c in oc if by_ep[c]); b11_e += oe; b11_ep += oep
    tools_e = '/'.join(sorted({NAMES[t] for c in oc for t in by_e[c]})) or '--'
    tex.append(f"{label} & {guard_evidence.get(op, '?')} & {len(oc)} & {oe} & {oep} & {tools_e} \\\\")
tex += [r'\midrule', f"Total & -- & {len(b11)} & {b11_e} & {b11_ep} & \\\\", r'\bottomrule', r'\end{tabular*}', r'\end{table*}']
open(os.path.join(TAB, 'missing_guards_operation.tex'), 'w').write('\n'.join(tex) + '\n')

# ---- Numbers quoted in the text ----------------------------------------------------------
status = collections.defaultdict(dict)
for r in rows('pairs.csv'):
    if r['case'] in included and r['tool'] in TOOLS:
        status[r['tool']][r['case']] = ('failed' if r['strict'] == 'F' else
                                       'complete' if r['primary'] == 'yes' else 'partial')
execution = {t: dict(collections.Counter(status[t].values())) for t in TOOLS}

# DLT examples: the DLT criterion (any finding SmartBugs classifies as access control,
# anywhere in the file) versus exact correspondence with the designated defect.
dasp = collections.defaultdict(set)
for r in csv.DictReader(open(os.path.join(ROOT, 'evaluation', 'smartbugs_dasp2_rules.csv'))):
    dasp[r['tool']].add(r['normalized_rule'])
norm = lambda s: re.sub(r'[^a-z0-9]', '', s.lower())
def dlt_criterion(tool, rule):
    r = norm(rule)
    if tool == 'mythril':
        return any(r.endswith(x) or x.endswith(r[5:]) for x in dasp['mythril']) or \
            any(k in rule for k in ('SWC-105', 'SWC-106', 'SWC-115', 'SWC-124'))
    return r in dasp.get(tool, set())

dlt_ids = sorted(r['input_id'] for r in csv.DictReader(open(os.path.join(ROOT, 'tool_inputs', 'inputs.csv')))
                 if r['dataset'] == 'dlt')
run_ok = {(r['tool'], r['input_id']) for r in rows('run_status.csv') if r['status'] in ('ok', 'partial')}
crit = collections.defaultdict(set); exact = collections.defaultdict(set)
for f in rows('findings.csv'):
    if f['input_id'] in dlt_ids and f['in_case_code'] != 'False' and dlt_criterion(f['tool'], f['rule']):
        crit[f['tool']].add(f['input_id'])
for c in rows('correspondence.csv'):
    if c['input_id'] in dlt_ids and c['correspondence'] == 'exact':
        exact[c['tool']].add(c['input_id'])
dlt = {t: dict(completed=sum((t, i) in run_ok for i in dlt_ids), dlt_criterion=len(crit[t]), exact=len(exact[t]))
       for t in ['mando', 'ccc'] + TOOLS}

numbers = {
    'candidate_pairs': len(manifest),
    'included_pairs': len(included),
    'leaves_covered_by_included_pairs': len(per_leaf),
    'tests_on_candidate_pairs': 4 * len(manifest),
    'tests_on_included_pairs': 4 * len(included),
    'legacy_pairs_solc_0_4_24': sum(1 for m in manifest.values() if m['solc'].startswith('0.4')),
    'pairs_fixed_in_one_or_two_lines': sum(1 for m in manifest.values() if 0 < int(m['diff_lines']) <= 2),
    'execution_on_included_pairs': execution,
    'distinguished_by_at_least_one_tool': {'E': dist_e, 'E+P': dist_ep},
    'pairs_added_by_partial_correspondence': sorted(c for c in included if by_ep[c] and not by_e[c]),
    'b11_distinguished': {'pairs': len(b11), 'E': b11_e, 'E+P': b11_ep},
    'per_tool_totals_E_EP_n': {t: dict(zip(('E', 'E+P', 'n'), tot[t])) for t in TOOLS},
    'dlt_examples': dlt,
}
json.dump(numbers, open(os.path.join(ROOT, 'results', 'numbers.json'), 'w'), indent=1)
print(json.dumps({k: numbers[k] for k in ('included_pairs', 'distinguished_by_at_least_one_tool', 'b11_distinguished')}))
