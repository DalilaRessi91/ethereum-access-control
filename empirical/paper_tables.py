"""Build the tables and numbers of the empirical section from results/empirical/*.csv.

Outputs: results/tables/{sender_checks,condition_forms,ac_abstractions,operation_inventory,phase_mode}.tex,
         results/empirical/guard_evidence_by_operation.csv (used by the B.1.1 detection table),
         results/numbers_empirical.json
"""
import csv, json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EMP = os.path.join(ROOT, 'results', 'empirical')
TAB = os.path.join(ROOT, 'results', 'tables')
os.makedirs(TAB, exist_ok=True)

OPS = [('state_write', 'State write', 'state write'), ('call_with_value_option', 'Call with value', 'call with value'),
       ('transfer_or_send_name_only', 'transfer/send', 'transfer/send'),
       ('role_management_name_only', 'Role management', 'role management'),
       ('selfdestruct_name_only', 'selfdestruct', 'selfdestruct'), ('ownership', 'Ownership', 'ownership'),
       ('mint', 'Mint', 'mint'), ('burn', 'Burn', 'burn'), ('upgrade', 'Upgrade', 'upgrade'),
       ('delegatecall', 'delegatecall', 'delegatecall'), ('pause', 'Pause', 'pause'), ('unpause', 'Unpause', 'unpause')]


def read(name):
    return list(csv.DictReader(open(os.path.join(EMP, name))))


def n(x):
    return f'{int(x):,}'


def pct(a, b):
    return f'{100 * a / b:.2f}' if b else '--'


def table(name, head, rows, foot):
    open(os.path.join(TAB, name), 'w').write(head + '\n' + '\n'.join(' & '.join(r) + r' \\' for r in rows) + '\n' + foot + '\n')


# ---- file outcomes ------------------------------------------------------------------
outcomes = {(r['mode'], r['status']): int(r['files']) for r in read('file_outcomes.csv')}
ok = sum(v for (m, s), v in outcomes.items() if s == 'ok'); total = sum(outcomes.values())

# ---- sender equality: regex vs AST ----------------------------------------------------
cmp_rows = {r['construct']: r for r in read('sender_comparison.csv')}
cmp_files = {r['outcome']: int(r['files']) for r in read('sender_comparison_files.csv')}
rows = [[k, n(cmp_rows[k]['regex_occurrences']), n(cmp_rows[k]['regex_files']),
         n(cmp_rows[k]['ast_occurrences']), n(cmp_rows[k]['ast_files'])] for k in ('require', 'if', 'assert')]
rows.append(['Any', '--', n(cmp_rows['any']['regex_files']), '--', n(cmp_rows['any']['ast_files'])])
table('sender_checks.tex', r'''\begin{table}[htbp]
\centering
\small
\setlength{\tabcolsep}{4pt}
\caption{Comparison of sender-equality recognition on ''' + n(cmp_files['files']) + r''' hash-matched files. Occurrences and affected files are reported separately.}
\label{tab:sender-checks}
\begin{tabular}{lrrrr}
\toprule
& \multicolumn{2}{c}{Regex} & \multicolumn{2}{c}{AST} \\
\cmidrule(lr){2-3}\cmidrule(lr){4-5}
Construct & Occurrences & Files & Occurrences & Files \\
\midrule''', rows, r'''\bottomrule
\end{tabular}
\end{table}''')

# ---- condition forms ----------------------------------------------------------------------
cond = {r['construct']: r for r in read('conditions.csv')}
rows = [[label, n(cond[k]['all']), n(cond[k]['identity_subset']), n(cond[k]['msg.sender']), n(cond[k]['tx.origin']),
         n(cond[k]['_msgSender'])] for k, label in (('require', 'require'), ('if', 'if'), ('assert', 'assert'), ('ternary', 'Ternary'))]
table('condition_forms.tex', r'''\begin{table}[htbp]
\centering
\small
\setlength{\tabcolsep}{4pt}
\caption{Conditional syntax and caller-related expressions. Expression columns count conditions containing the indicated form and may overlap.}
\label{tab:condition-forms}
\begin{tabular}{lrrrrr}
\toprule
Construct & \shortstack{All\\conditions} & \shortstack{Identity\\subset} & \code{msg.sender} & \code{tx.origin} & \code{\_msgSender} \\
\midrule''', rows, r'''\bottomrule
\end{tabular}
\end{table}''')

# ---- AC abstractions ------------------------------------------------------------------------
ab = {r['evidence']: r for r in read('abstractions.csv')}
rows = []
for key, label in (('access-package import path', 'Access-package import path'), ('matching direct base name', 'Matching direct base name'),
                   ('named AC modifier', 'Named AC modifier'), ('named AC call', 'Named AC call'), ('import and base name', 'Import and base name')):
    r = ab[key]
    rows.append([label, n(r['occurrences']) if r['occurrences'] else '--', n(r['files']), pct(int(r['files']), ok)])
table('ac_abstractions.tex', r'''\begin{table}[htbp]
\centering
\small
\setlength{\tabcolsep}{4pt}
\caption{Evidence of conventional AC abstractions. Percentages use the ''' + n(ok) + r''' successful source files; rows may overlap.}
\label{tab:opz-ac-imports}
\begin{tabular}{lrrr}
\toprule
Evidence & Occurrences & Files & Files (\%) \\
\midrule''', rows, r'''\bottomrule
\end{tabular}
\end{table}''')

# ---- operations -----------------------------------------------------------------------------
agg = {}
for r in read('operation_aggregates.csv'):
    agg[(r['mode'], r['phase'], r['unit'], r['category'], r['evidence'], r['policy'])] = {k: int(v) for k, v in r.items() if v.isdigit()}
A = lambda cat, phase, unit, mode='combined', ev='all_evidence', pol='all': agg.get((mode, phase, unit, cat, ev, pol), {})

inv_rows, phase_rows, guard_rows, delegate = [], [], [], {}
for cat, label, op in OPS:
    inv, rs, rp = A(cat, 'inventory', 'site'), A(cat, 'runtime', 'site'), A(cat, 'runtime', 'pair')
    inv_rows.append([label, n(inv['total']), n(rs['total']), n(rp['total']),
                     pct(rp['guarded_only'], rp['total']), pct(rp['mixed'], rp['total']), pct(rp['without_only'], rp['total']),
                     pct(rs['guarded_only'], rs['total']), pct(rs['mixed'], rs['total']), pct(rs['without_only'], rs['total'])])
    guard_rows.append(dict(operation=op, runtime_pairs_guarded_pct=pct(rp['guarded_only'], rp['total'])))
    typed, file_ = A(cat, 'runtime', 'pair', 'typed_unit'), A(cat, 'runtime', 'pair', 'file_fallback')
    cp = A(cat, 'constructor', 'pair')
    ev = lambda d: d['guarded_only'] + d['mixed']
    phase_rows.append([label, n(inv['total'] - rs['total'] - inv['no_entry']), pct(inv['total'] - rs['total'], inv['total']),
                       pct(ev(typed), typed['total']), pct(ev(file_), file_['total']), pct(rp['incomplete'], rp['total']),
                       n(cp['total']), pct(ev(cp), cp['total']), pct(cp['incomplete'], cp['total'])])
    if cat == 'delegatecall':
        for mode in ('combined', 'typed_unit', 'file_fallback'):
            i, s = A(cat, 'inventory', 'site', mode), A(cat, 'runtime', 'site', mode)
            delegate[mode] = dict(sites=i['total'], without_runtime=i['total'] - s['total'], pct=pct(i['total'] - s['total'], i['total']))

table('operation_inventory.tex', r'''\begin{table*}[t]
\centering
\caption{Operation inventory and authorization evidence. G: only chains with candidate guard evidence; M: mixed; U: only chains without identified evidence. G, M and U percentages use the respective runtime pair or site population. Inventory counts all recognized sites, and categories may overlap.}
\label{tab:operation-inventory}
\label{tab:runtime-pairs}
\label{tab:runtime-sites}
\small
\setlength{\tabcolsep}{3pt}
\renewcommand{\arraystretch}{1.1}
\begin{tabular*}{\textwidth}{@{\extracolsep{\fill}}l rr rrrr rrr@{}}
\toprule
& \multicolumn{2}{c}{Inventory} & \multicolumn{4}{c}{Runtime entry--site pairs} & \multicolumn{3}{c}{Runtime sites} \\
\cmidrule(lr){2-3}\cmidrule(lr){4-7}\cmidrule(lr){8-10}
Operation & \shortstack{All\\sites} & \shortstack{Runtime\\sites} & Pairs & G (\%) & M (\%) & U (\%) & G (\%) & M (\%) & U (\%) \\
\midrule''', inv_rows, r'''\bottomrule
\end{tabular*}
\end{table*}''')
table('phase_mode.tex', r'''\begin{table*}[t]
\centering
\caption{Analysis context and coverage. Constructor-only counts and no-runtime percentages refer to the inventory (the latter includes constructor-only sites). Typed and file columns report runtime pairs with candidate guard evidence on at least one observed chain in the respective analysis mode. Incomplete percentages are independent of evidence class and use the respective runtime or construction pair population.}
\label{tab:phase-mode}
\small
\setlength{\tabcolsep}{3pt}
\renewcommand{\arraystretch}{1.1}
\begin{tabular*}{\textwidth}{@{\extracolsep{\fill}}l rr rrr rrr@{}}
\toprule
& \multicolumn{2}{c}{Site coverage} & \multicolumn{3}{c}{Runtime pairs} & \multicolumn{3}{c}{Construction pairs} \\
\cmidrule(lr){2-3}\cmidrule(lr){4-6}\cmidrule(lr){7-9}
Operation & \shortstack{Constructor\\only} & \shortstack{No runtime\\(\%)} & \shortstack{Typed\\evidence (\%)} & \shortstack{File\\evidence (\%)} & \shortstack{Incomplete\\(\%)} & Pairs & \shortstack{Evidence\\(\%)} & \shortstack{Incomplete\\(\%)} \\
\midrule''', phase_rows, r'''\bottomrule
\end{tabular*}
\end{table*}''')
with open(os.path.join(EMP, 'guard_evidence_by_operation.csv'), 'w', newline='') as fh:
    w = csv.DictWriter(fh, fieldnames=['operation', 'runtime_pairs_guarded_pct']); w.writeheader(); w.writerows(guard_rows)

# ---- numbers quoted in the text --------------------------------------------------------------
def any_evidence(cat, mode='combined', ev='all_evidence', pol='all'):
    d = A(cat, 'runtime', 'pair', mode, ev, pol)
    return pct(d['guarded_only'] + d['mixed'], d['total'])

ts = A('transfer_or_send_name_only', 'runtime', 'site'); tp = A('transfer_or_send_name_only', 'runtime', 'pair')
numbers = {
    'files': {'total': total, 'analyzed': ok, 'analyzed_pct': pct(ok, total),
              'typed_unit': outcomes.get(('typed_unit', 'ok'), 0), 'file_level': outcomes.get(('file_fallback', 'ok'), 0),
              'failures': {s: v for (m, s), v in outcomes.items() if s != 'ok'}},
    'sender_equality': {'ast_files': int(cmp_rows['any']['ast_files']), 'ast_pct': pct(int(cmp_rows['any']['ast_files']), ok),
                        'regex_files': int(cmp_rows['any']['regex_files']), 'regex_pct': pct(int(cmp_rows['any']['regex_files']), ok),
                        **{k: v for k, v in cmp_files.items() if k != 'files'},
                        'full_manifest_regex_require': [int(cmp_rows['require']['full_manifest_regex_occurrences']),
                                                         int(cmp_rows['require']['full_manifest_regex_files'])],
                        'full_manifest_regex_any_files': int(cmp_rows['any']['full_manifest_regex_files'])},
    'conditions': {'all': sum(int(cond[k]['all']) for k in cond),
                   'require_root_owner': [int(cond['require']['sender_equality_root_owner']), pct(int(cond['require']['sender_equality_root_owner']), int(cond['require']['sender_equality']))],
                   'require_nested': [int(cond['require']['sender_equality_nested']), pct(int(cond['require']['sender_equality_nested']), int(cond['require']['sender_equality']))],
                   'require_identity_boolean': [int(cond['require']['identity_with_boolean']), pct(int(cond['require']['identity_with_boolean']), int(cond['require']['identity_subset']))],
                   'if_identity_boolean': [int(cond['if']['identity_with_boolean']), pct(int(cond['if']['identity_with_boolean']), int(cond['if']['identity_subset']))]},
    'base_name_by_mode': {r['evidence']: [int(r['files']), int(r['occurrences']), pct(int(r['files']), int(r['occurrences']))]
                          for r in read('abstractions.csv') if r['evidence'].startswith('matching direct base name, ')},
    'delegatecall_without_runtime': delegate,
    'transfer_send_mixed': {'sites': [ts['mixed'], ts['total'], pct(ts['mixed'], ts['total'])],
                            'pairs': [tp['mixed'], tp['total'], pct(tp['mixed'], tp['total'])]},
    'any_evidence_runtime_pairs': {c: any_evidence(c) for c in ('ownership', 'mint')},
    'resolved_vs_name_only': {c: {'resolved': any_evidence(c, ev='resolved'), 'name': any_evidence(c, ev='name')}
                              for c in ('ownership', 'pause', 'unpause')},
    'without_zero_and_origin': {c: {'all': any_evidence(c), 'restricted': any_evidence(c, pol='other')}
                                for c in ('ownership', 'pause', 'unpause', 'mint', 'transfer_or_send_name_only')},
}
json.dump(numbers, open(os.path.join(ROOT, 'results', 'numbers_empirical.json'), 'w'), indent=1)
print('empirical tables written')
