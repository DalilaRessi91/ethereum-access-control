"""Generate the detection tables and numbers reported in the paper from the scoring outputs.

Inputs:  benchmark/manifest.csv, results/scoring/{pair_outcomes,finding_labels,other_leaf}.csv
         (written by evaluation/score.py), results/derived/{findings,run_status}.csv,
         evaluation/smartbugs_dasp2_rules.csv, results/empirical/guard_evidence_by_operation.csv
Outputs: results/tables/mechanism_detection.tex     paired discrimination by leaf and tool
         results/tables/missing_guards_operation.tex B.1.1 by privileged operation
         results/tables/detection_situations.tex     per tool: why a pair is or is not distinguished
         results/numbers.json                        every other number quoted in the text

Primary evaluation: manifest pairs with in_primary_evaluation = yes. For each tool a pair counts
only if both inputs were analysed completely (no error, no incomplete analysis).
E: distinguished with Exact findings (strict); E+P: with Exact or Partial findings (relaxed).
Adding Partial findings can also lose a pair (a Partial finding on the safe version), so the
E+P count is not necessarily larger than the E count.
"""
import collections, csv, json, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SC = os.path.join(ROOT, 'results', 'scoring')
DER = os.path.join(ROOT, 'results', 'derived')
TAB = os.path.join(ROOT, 'results', 'tables')
os.makedirs(TAB, exist_ok=True)

TOOLS = ['slither', 'mythril', 'aderyn', 'semgrep', 'solhint', 'smartcheck', 'wake', 'somo', 'achecker']
NAMES = dict(slither='Slither', mythril='Mythril', aderyn='Aderyn', semgrep='Semgrep', solhint='Solhint',
             smartcheck='SmartCheck', wake='Wake', somo='SoMo', achecker='AChecker')
LEAVES = ['B.1.1', 'B.1.2', 'B.2.1', 'B.2.2', 'B.3.1', 'B.3.2', 'B.4.1', 'B.4.2', 'B.4.3', 'B.4.4',
          'B.5', 'B.6.1', 'B.6.2', 'B.6.3', 'B.7']
OP_ORDER = ['ownership', 'role management', 'state write', 'transfer/send', 'call with value', 'mint', 'burn',
            'upgrade', 'pause', 'unpause', 'selfdestruct', 'delegatecall']
OP_LABEL = {'ownership': 'Ownership', 'role management': 'Role management', 'state write': 'State write',
            'transfer/send': 'Transfer/send', 'call with value': 'Call with value', 'mint': 'Mint', 'burn': 'Burn',
            'upgrade': 'Upgrade', 'pause': 'Pause', 'unpause': 'Unpause', 'selfdestruct': 'Contract destruction',
            'delegatecall': 'Delegatecall'}
SITUATIONS = ['detected', 'not discriminated', 'safe only', 'missed', 'exact rule not applicable to the form',
              'no exact rule', 'incomplete', 'error']


def read(path):
    return list(csv.DictReader(open(path)))


manifest = {m['case_id']: m for m in read(os.path.join(ROOT, 'benchmark', 'manifest.csv'))}
included = sorted(c for c, m in manifest.items() if m['in_primary_evaluation'] == 'yes')
outcomes = [p for p in read(os.path.join(SC, 'pair_outcomes.csv')) if p['scorer'] in TOOLS]
primary = [p for p in outcomes if p['case'] in included]
complete = [p for p in primary if p['strict'] not in ('error', 'incomplete')]

n = collections.Counter(); e = collections.Counter(); ep = collections.Counter()
by_e = collections.defaultdict(set); by_ep = collections.defaultdict(set)
for p in complete:
    k = (p['scorer'], p['leaf'])
    n[k] += 1
    if p['strict'] == 'D':
        e[k] += 1; by_e[p['case']].add(p['scorer'])
    if p['relaxed'] == 'D':
        ep[k] += 1; by_ep[p['case']].add(p['scorer'])
dist_e = sum(1 for c in included if by_e[c]); dist_ep = sum(1 for c in included if by_ep[c])
per_leaf = collections.Counter(manifest[c]['leaf'] for c in included)
assert sum(per_leaf.values()) == len(included)


# ---- Table: paired discrimination by leaf -------------------------------------------------------
def cell(t, leaf):
    k = (t, leaf)
    return '--' if n[k] == 0 else f'{e[k]}/{ep[k]}/{n[k]}'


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

# ---- Table: missing guards (B.1.1) by operation --------------------------------------------------
ge_path = os.path.join(ROOT, 'results', 'empirical', 'guard_evidence_by_operation.csv')
guard_evidence = {r['operation']: r['runtime_pairs_guarded_pct'] for r in read(ge_path)} if os.path.exists(ge_path) else {}
b11 = [c for c in included if manifest[c]['leaf'] == 'B.1.1']
ops = OP_ORDER + sorted({manifest[c]['operation'] for c in b11} - set(OP_ORDER))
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
for op in ops:
    oc = [c for c in b11 if manifest[c]['operation'] == op]
    if not oc:
        continue
    oe = sum(1 for c in oc if by_e[c]); oep = sum(1 for c in oc if by_ep[c]); b11_e += oe; b11_ep += oep
    tools_e = '/'.join(sorted({NAMES[t] for c in oc for t in by_e[c]})) or '--'
    tex.append(f"{OP_LABEL.get(op, op)} & {guard_evidence.get(op, '--')} & {len(oc)} & {oe} & {oep} & {tools_e} \\\\")
tex += [r'\midrule', f"Total & -- & {len(b11)} & {b11_e} & {b11_ep} & \\\\", r'\bottomrule', r'\end{tabular*}', r'\end{table*}']
assert sum(1 for c in b11 if manifest[c]['operation'] in ops) == len(b11)
open(os.path.join(TAB, 'missing_guards_operation.tex'), 'w').write('\n'.join(tex) + '\n')

# ---- Table: detection situations per tool ---------------------------------------------------------
sit = {t: collections.Counter(p['situation'] for p in primary if p['scorer'] == t) for t in TOOLS}
tex = [r'''\begin{table*}[t]
\centering
\caption{Detection situations on the primary pairs, per tool (exact correspondence). \emph{No exact rule}: no rule of the tool targets the case's defect; \emph{not applicable}: a rule targets it but the case is written in a form outside the rule's pattern; \emph{missed}: an applicable rule exists but reports nothing at the defect.}
\label{tab:detection-situations}
\small
\setlength{\tabcolsep}{4pt}
\renewcommand{\arraystretch}{1.15}
\begin{tabular*}{\textwidth}{@{\extracolsep{\fill}}l rrrrrrrr@{}}
\toprule
Tool & Detected & Both & Safe only & Missed & Not applicable & No exact rule & Incomplete & Error \\
\midrule''']
for t in TOOLS:
    tex.append(NAMES[t] + ' & ' + ' & '.join(str(sit[t][s]) for s in SITUATIONS) + r' \\')
    assert sum(sit[t].values()) == len(included), (t, sum(sit[t].values()))
tex += [r'\bottomrule', r'\end{tabular*}', r'\end{table*}']
open(os.path.join(TAB, 'detection_situations.tex'), 'w').write('\n'.join(tex) + '\n')

# ---- Numbers quoted in the text ---------------------------------------------------------------------
execution = {t: dict(collections.Counter('complete' if p['strict'] not in ('error', 'incomplete') else p['strict']
                                         for p in primary if p['scorer'] == t)) for t in TOOLS}
origin = lambda c: 'detector' if manifest[c].get('origin', '').startswith('detector') else 'taxonomy/empirical'
by_origin = {o: dict(pairs=sum(1 for c in included if origin(c) == o),
                     E=sum(1 for c in included if origin(c) == o and by_e[c]),
                     EP=sum(1 for c in included if origin(c) == o and by_ep[c])) for o in ('taxonomy/empirical', 'detector')}

# DLT examples: findings SmartBugs classifies as access control (the DLT criterion). They have no
# safe version and no case specification, so they are not scored with E/P.
dasp = collections.defaultdict(set)
for r in read(os.path.join(ROOT, 'evaluation', 'smartbugs_dasp2_rules.csv')):
    dasp[r['tool']].add(r['normalized_rule'])
norm = lambda s: re.sub(r'[^a-z0-9]', '', s.lower())


def dlt_criterion(tool, rule):
    r = norm(rule)
    if tool == 'mythril':
        return any(r.endswith(x) or x.endswith(r[5:]) for x in dasp['mythril']) or \
            any(k in rule for k in ('SWC-105', 'SWC-106', 'SWC-115', 'SWC-124'))
    return r in dasp.get(tool, set())


dlt_ids = sorted(r['input_id'] for r in read(os.path.join(ROOT, 'tool_inputs', 'inputs.csv')) if r['dataset'] == 'dlt')
run_ok = {(r['tool'], r['input_id']) for r in read(os.path.join(DER, 'run_status.csv')) if r['status'] in ('ok', 'partial')}
crit = collections.defaultdict(set)
for f in read(os.path.join(DER, 'findings.csv')):
    if f['input_id'] in dlt_ids and f['in_case_code'] != 'False' and dlt_criterion(f['tool'], f['rule']):
        crit[f['tool']].add(f['input_id'])
dlt = {t: dict(completed=sum((t, i) in run_ok for i in dlt_ids), dlt_criterion=len(crit[t])) for t in ['mando', 'ccc'] + TOOLS}

# Compositional case: forwarder property on the shared contract, paired outcome on the library.
labels = read(os.path.join(SC, 'finding_labels.csv'))
compositional = sorted(c for c, m in manifest.items() if m['in_primary_evaluation'] == 'compositional')
compositional_results = {}
for c in compositional:
    res = {}
    for t in TOOLS:
        fwd = any(l['scorer'] == t and l['case'] == c and l['version'] == 'proxy' and l['label'] == 'forwarder property' for l in labels)
        p = next((x for x in outcomes if x['scorer'] == t and x['case'] == c), None)
        res[t] = dict(forwarder='reported' if fwd else 'not reported',
                      library_E=p['strict'] if p else 'missing', library_EP=p['relaxed'] if p else 'missing')
    compositional_results[c] = res

other = [r for r in read(os.path.join(SC, 'other_leaf.csv')) if r['scorer'] in TOOLS] if os.path.exists(os.path.join(SC, 'other_leaf.csv')) else []

numbers = {
    'manifest_rows': len(manifest),
    'included_pairs': len(included),
    'pairs_by_origin': by_origin,
    'compositional_cases': compositional,
    'compositional_results': compositional_results,
    'leaves_covered_by_included_pairs': len(per_leaf),
    'tests_on_included_pairs': 4 * len(included),
    'legacy_pairs_solc_0_4_24': sum(1 for c in included if manifest[c]['solc'].startswith('0.4')),
    'pairs_fixed_in_one_or_two_lines': sum(1 for c in included if 0 < int(manifest[c]['diff_lines']) <= 2),
    'execution_on_included_pairs': execution,
    'distinguished_by_at_least_one_tool': {'E': dist_e, 'E+P': dist_ep},
    'pairs_added_by_partial_correspondence': sorted(c for c in included if by_ep[c] and not by_e[c]),
    'pairs_lost_by_partial_correspondence': sorted(c for c in included if by_e[c] and not by_ep[c]),
    'b11_distinguished': {'pairs': len(b11), 'E': b11_e, 'E+P': b11_ep},
    'per_tool_totals_E_EP_n': {t: dict(zip(('E', 'E+P', 'n'), tot[t])) for t in TOOLS},
    'detection_situations': {t: dict(sit[t]) for t in TOOLS},
    'other_leaf_findings': {'total': len(other), 'by_tool': dict(collections.Counter(r['scorer'] for r in other))},
    'dlt_examples': dlt,
}
json.dump(numbers, open(os.path.join(ROOT, 'results', 'numbers.json'), 'w'), indent=1)
print(json.dumps({k: numbers[k] for k in ('included_pairs', 'distinguished_by_at_least_one_tool', 'b11_distinguished', 'pairs_by_origin')}))
