"""Every number and table row of the detection results (Sections 7 and 8, Appendix C).
Reads the stored scoring (run score.py, llm_findings.py and pair_results.py first) and writes
results/scoring/finding_results.csv, results/scoring/numbers.json and results/paper_detection.json.

Conventions stated in the paper
- Primary population: 137 pairs; a pair is distinguished when the defective version has an Exact
  finding and the corrected version none (Exact correspondence unless stated).
- Detectors: one execution. LLMs producing findings: values are means over complete repetitions;
  a pair is 'consistently' distinguished when it is distinguished in every repetition.
- Binary classifiers have no property: they enter the outcome table and the metrics only.
- An input without a valid response is a failed analysis.
- Contract-level metrics exclude pairs with an error or incomplete analysis; averages give each
  subcategory (leaf of the taxonomy) the same weight, a subcategory without positive predictions has precision 0.
  They are not reported for an approach that completes the analysis of no pair in some subcategory."""
from decimal import Decimal, ROUND_HALF_UP
import sys, os, csv, json, re, statistics, collections
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
OUTS = os.path.join(ROOT, 'results', 'scoring')
_ARGS = sys.argv[1:]; sys.argv = ['x']; sys.path.insert(0, HERE)
import score as S
sys.argv = ['x'] + _ARGS

# ---------- part A: finding labels and repetition counts ----------
_LLMS = ['openai_gpt-oss-120b', 'qwen_qwen3.8-27b', 'ollama_nemotron-3-nano_30b', 'ollama_glm-4.7-flash_q4_K_M', 'hkt-vul-deepseek-r1-8b']
_BIN = ['evullm-trustllm', 'evullm-evullm']
_TOOLS = ['slither', 'mythril', 'aderyn', 'wake', 'semgrep', 'achecker', 'solhint', 'smartcheck', 'somo']
_N_PRIMARY = 137
_VOC = {}
for prop, leaves in S.RULES.values(): _VOC.setdefault(prop, set()).update(leaves)
for r in S.read('llm_vocabulary.csv'): _VOC.setdefault(r['property'], set()).update(r['leaves'].split(';'))

def _finding_rows():
    out = []
    def lab(f):
        cid, kind = S.split_input(f['input_id'])
        if cid not in S.CASES: return None, ''
        if f['property'] in ('none', 'not-at-relevant-location'): return 'N', 'no vocabulary property' if f['property'] == 'none' else 'not at a relevant location'
        if f['property'] == 'unannotated': return 'unannotated', ''
        return S.label(S.CASES[cid], kind, f['property'], f['leaves'], f['function'], f['line'], f['input_id'])
    tf, _ = S.tool_findings()
    for f in tf:
        l, why = lab(f)
        if l is None: continue
        cid, kind = S.split_input(f['input_id'])
        out.append(dict(scorer=f['scorer'], family='tool', run=1, input_id=f['input_id'], case=cid, version=kind, finding=f['rule'],
                        function=f['function'], line=f['line'], property=f['property'], confidence='', label=l, reason=why, text=f['text'][:160]))
    props = list(csv.DictReader(open(os.path.join(S.SPEC, 'llm_properties.csv'))))
    conf = {(r['model'], r['run'], r['input_id'], r['finding']): r['confidence'] for r in props}
    for m in _LLMS[:-1]:
        for run in (1, 2, 3):
            fs, st = S.llm_findings(m, run, _VOC)
            for f in fs:
                l, why = lab(f)
                if l is None: continue
                cid, kind = S.split_input(f['input_id'])
                k = f['rule'].split()[-1]
                out.append(dict(scorer=m, family='llm', run=run, input_id=f['input_id'], case=cid, version=kind, finding=k, function=f['function'],
                                line=f['line'], property=f['property'], confidence=conf.get((m, str(run), f['input_id'], k), ''), label=l, reason=why, text=f['text']))
    H = _LLMS[-1]
    ann = {(r['model'], r['run'], r['input_id'], r['finding']): r for r in props if r['model'] == H}
    at = {r['finding_id']: r for r in csv.DictReader(open(os.path.join(ROOT, 'results', 'derived', 'llm_findings.csv'))) if r['model'] == H}
    for (m, run, iid, k), a in ann.items():
        fid = f'{m}|{run}|{iid}|{k}'
        f = dict(input_id=iid, property=a['property'], leaves=_VOC.get(a['property'], set()), function=at[fid]['function'] if fid in at else a['function'], line='')
        l, why = lab(f)
        if l is None: continue
        cid, kind = S.split_input(iid)
        out.append(dict(scorer=H, family='llm', run=int(run), input_id=iid, case=cid, version=kind, finding=k, function=f['function'], line='',
                        property=a['property'], confidence=a['confidence'], label=l, reason=why, text=a['text']))
    return out

_pairs = list(csv.DictReader(open(os.path.join(OUTS, 'pair_results.csv'))))
_finds = _finding_rows()
with open(os.path.join(OUTS, 'finding_results.csv'), 'w', newline='') as fh:
    w = csv.DictWriter(fh, fieldnames=list(_finds[0]), lineterminator='\n'); w.writeheader(); w.writerows(_finds)
_prim = [r for r in _pairs if r['population'] == 'yes']
_cases = sorted({r['case'] for r in _prim})
def _complete_runs(s):
    runs = sorted({int(r['run']) for r in _pairs if r['scorer'] == s})
    return [run for run in runs if sum(1 for r in _pairs if r['scorer'] == s and int(r['run']) == run and r['population'] == 'yes') == _N_PRIMARY]
_no_rule = {c for c in _cases if all(r['situation'] in ('no exact rule', 'exact rule not applicable to the form', 'error', 'incomplete')
                                     for r in _prim if r['case'] == c and r['scorer'] in _TOOLS)}
_N = {'pairs_without_applicable_exact_rule_in_any_tool': len(_no_rule),
      'llm': {s: {'runs': sorted({int(r['run']) for r in _pairs if r['scorer'] == s}), 'complete_runs': _complete_runs(s)} for s in _LLMS + _BIN}}
json.dump(_N, open(os.path.join(OUTS, 'numbers.json'), 'w'), indent=1)

# ---------- part B: macros ----------
from decimal import Decimal, ROUND_HALF_UP
import csv, json, collections, statistics, os, re, sys
PALL = list(csv.DictReader(open(os.path.join(OUTS, 'pair_results.csv'))))
P = [r for r in PALL if r['population'] == 'yes']
F = list(csv.DictReader(open(os.path.join(OUTS, 'finding_results.csv'))))
N = json.load(open(os.path.join(OUTS, 'numbers.json')))
TOOLS = ['slither', 'mythril', 'aderyn', 'wake', 'semgrep', 'achecker', 'solhint', 'smartcheck', 'somo']
LLMS = ['openai_gpt-oss-120b', 'qwen_qwen3.8-27b', 'ollama_nemotron-3-nano_30b', 'ollama_glm-4.7-flash_q4_K_M', 'hkt-vul-deepseek-r1-8b']
BIN = ['evullm-trustllm', 'evullm-evullm']
NAME = {'slither': 'Slither', 'mythril': 'Mythril', 'aderyn': 'Aderyn', 'wake': 'Wake', 'semgrep': 'Semgrep', 'achecker': 'AChecker',
        'solhint': 'Solhint', 'smartcheck': 'SmartCheck', 'somo': 'SoMo', 'openai_gpt-oss-120b': 'GPT-OSS 120B', 'qwen_qwen3.8-27b': 'Qwen3.8 27B',
        'ollama_nemotron-3-nano_30b': 'Nemotron 30B', 'ollama_glm-4.7-flash_q4_K_M': 'GLM-4.7-flash', 'hkt-vul-deepseek-r1-8b': 'HKT-SmartAudit 8B',
        'evullm-trustllm': 'TrustLLM 7B', 'evullm-evullm': 'EVuLLM d200 7B'}
SHORT = {'openai_gpt-oss-120b': 'GPT-OSS', 'qwen_qwen3.8-27b': 'Qwen', 'ollama_nemotron-3-nano_30b': 'Nemotron',
         'ollama_glm-4.7-flash_q4_K_M': 'GLM', 'hkt-vul-deepseek-r1-8b': 'HKT'}
LEAFNAME = {'B.1.1': 'Missing guards', 'B.1.2': 'Misapplied guards', 'B.2.1': 'Origin authorization', 'B.2.2': '\\texttt{tx.origin} as identity',
            'B.3.1': 'Variable visibility', 'B.3.2': 'Function visibility', 'B.4.1': 'Uninitialized contracts', 'B.4.2': 'Re-initialization',
            'B.4.3': 'Inherited initialization', 'B.4.4': 'Misnamed constructor', 'B.5': 'Signature authorization', 'B.6.1': 'Forwarded call data',
            'B.6.2': 'Delegated-call targets', 'B.6.3': 'External-call authorization', 'B.7': 'Gas limitations'}
RUNS = {**{t: ['1'] for t in TOOLS}, **{s: [str(x) for x in N['llm'][s]['complete_runs']] for s in LLMS + BIN}}
BAD = {'error', 'incomplete', 'unannotated', 'missing'}
CASES = sorted({r['case'] for r in P})
INFO = {r['case']: r for r in P if r['scorer'] == 'slither'}
ROW = {(r['scorer'], r['run'], r['case']): r for r in PALL}
LEAVES = sorted({INFO[c]['leaf'] for c in CASES}, key=lambda x: [int(t) for t in x.replace('B.', '').split('.')])
def L(xs): return ', '.join(xs[:-1]) + ' and ' + xs[-1] if len(xs) > 1 else (xs[0] if xs else 'none')
esc = lambda x: x.replace('_', '\\_')

def dist(s, run, crit='strict'): return {c for c in CASES if ROW.get((s, run, c), {}).get(crit) == 'D'}
def frac(s, c, crit='strict'):  # share of complete repetitions in which the pair is distinguished
    rs = RUNS[s]; return sum(ROW.get((s, r, c), {}).get(crit) == 'D' for r in rs) / len(rs) if rs else 0.0
def consistent(s): return {c for c in CASES if frac(s, c) == 1.0}
def some(s): return {c for c in CASES if frac(s, c) > 0}
def leaf_cases(lf): return {c for c in CASES if INFO[c]['leaf'] == lf}
def norule(t, cs):
    sit = [ROW[(t, '1', c)]['situation'] for c in cs if (t, '1', c) in ROW]
    return bool(sit) and all(x == 'no exact rule' for x in sit)
DET = set().union(*[dist(t, '1') for t in TOOLS])
LLMC = set().union(*[consistent(s) for s in LLMS])
def nleaves(cs): return sum(1 for lf in LEAVES if cs & leaf_cases(lf))
def fmt(x): return f'{x:.0f}' if abs(x - round(x)) < 1e-9 else f'{x:.1f}'
def mean_count(s, cs, crit='strict'): return sum(frac(s, c, crit) for c in cs)
def detrec(cs): return {c for c in cs if any(ROW.get((t, '1', c), {}).get('vul') == 'E' for t in TOOLS)}

M = {}
def m(name, val): M[name] = val
m('NPairs', len(CASES)); m('NLeaves', len(LEAVES))
m('DetPairs', len(DET)); m('DetLeaves', nleaves(DET)); m('LLMPairs', len(LLMC)); m('LLMLeaves', nleaves(LLMC))
best = max(TOOLS, key=lambda t: (nleaves(dist(t, '1')), len(dist(t, '1'))))
m('BestDetName', NAME[best]); m('BestDetLeaves', nleaves(dist(best, '1')))
bp = max(TOOLS, key=lambda t: len(dist(t, '1'))); m('BestDetPairsMax', len(dist(bp, '1'))); m('BestDetPairsName', NAME[bp])
m('NoRulePairs', N['pairs_without_applicable_exact_rule_in_any_tool'])
# pairs counted as outside every catalog where a detector that has a rule for the leaf did not complete the analysis
RULELEAVES = {'achecker': {'B.1.1', 'B.4.1', 'B.4.2', 'B.4.3', 'B.4.4', 'B.6.2'}, 'smartcheck': {'B.1.2', 'B.7', 'B.3.2', 'B.2.1', 'B.2.2'}}
_ok = ('no exact rule', 'exact rule not applicable to the form', 'error', 'incomplete')
_norule = [c for c in CASES if all(ROW[(t, '1', c)]['situation'] in _ok for t in TOOLS)]
m('NoRuleMasked', sum(1 for c in _norule if any(ROW[(t, '1', c)]['situation'] in ('error', 'incomplete') and INFO[c]['leaf'] in RULELEAVES[t] for t in RULELEAVES)))
m('NoRuleSure', len(_norule) - int(M['NoRuleMasked']))
m('DetUndist', len(CASES) - len(DET)); m('DetUndistWithRule', len(CASES) - len(DET) - N['pairs_without_applicable_exact_rule_in_any_tool'])
g = LLMS[0]
m('GptMean', fmt(mean_count(g, set(CASES)))); m('QwenMean', fmt(mean_count(LLMS[1], set(CASES)))); m('HktMean', fmt(mean_count(LLMS[4], set(CASES))))
m('GptLeaves', nleaves(some(g))); m('GptPct', f'{100 * mean_count(g, set(CASES)) / len(CASES):.0f}\\%')
m('DetOnly', len(DET - LLMC)); m('LLMOnly', len(LLMC - DET)); m('Neither', len(set(CASES) - DET - LLMC)); m('Both', len(DET & LLMC))
m('NeitherCases', ', '.join(esc(c) for c in sorted(set(CASES) - DET - LLMC)))
m('DetOnlyCases', ', '.join(esc(c) for c in sorted(DET - LLMC)))
anyrun = set().union(*[some(s) for s in LLMS])
m('AnyBoth', len(DET & anyrun)); m('AnyLLMOnly', len(anyrun - DET)); m('AnyDetOnly', len(DET - anyrun)); m('AnyNeither', len(set(CASES) - DET - anyrun))
m('AnyDetOnlyCases', ', '.join(esc(c) for c in sorted(DET - anyrun))); m('AnyNeitherCases', ', '.join(esc(c) for c in sorted(set(CASES) - DET - anyrun)))
m('DetUncoveredLeaves', L([lf for lf in LEAVES if not (DET & leaf_cases(lf))]))
m('LLMUncoveredLeaves', L([lf for lf in LEAVES if not (anyrun & leaf_cases(lf))]))
m('LLMInconsistentLeaves', L([lf for lf in LEAVES if not (LLMC & leaf_cases(lf))]))
m('DetBOne', f"{len(DET & leaf_cases('B.1.1'))} of {len(leaf_cases('B.1.1'))}"); m('DetBTwo', f"{len(DET & leaf_cases('B.1.2'))} of {len(leaf_cases('B.1.2'))}")

# ---- guard pairs (B.1) and the other pairs, separately ----
for key, cs in (('Guard', {c for c in CASES if INFO[c]['leaf'].startswith('B.1.')}), ('Other', {c for c in CASES if not INFO[c]['leaf'].startswith('B.1.')})):
    m(key + 'Pairs', len(cs)); m(key + 'Det', len(DET & cs)); v = sorted((mean_count(s_, cs) for s_ in LLMS), reverse=True)
    if key == 'Guard': m('GuardLLMRange', f'{fmt(v[-1])} to {fmt(v[0])}')
    else: m('OtherLLM', f'{fmt(v[0])}, {fmt(v[1])}, {fmt(v[-1])} to {fmt(v[2])}')
# ---- what a single detector achieves, against the union of the nine ----
import itertools
DT = {t: dist(t, '1') for t in TOOLS}
def tools_needed(cs): return next(k for k in range(len(TOOLS) + 1) for ts in itertools.combinations(TOOLS, k) if DET & cs <= set().union(*[DT[t] for t in ts]))
OP24 = {c for c in CASES if 'operation' in INFO[c]['controlled_axis'].split(';')}
m('OneToolOnly', sum(sum(c in DT[t] for t in TOOLS) == 1 for c in DET)); m('ToolsForUnion', tools_needed(set(CASES)))
m('ToolsForMissingGuards', tools_needed(leaf_cases('B.1.1'))); m('BestMissingGuards', max(len(DT[t] & leaf_cases('B.1.1')) for t in TOOLS))
m('LeavesNoCompleteDet', sum(not any(leaf_cases(lf) <= DT[t] for t in TOOLS) for lf in LEAVES))
m('BestDetGuard', max(len(DT[t] & leaf_cases('B.1.1') | DT[t] & leaf_cases('B.1.2')) for t in TOOLS)); m('BestDetOther', max(len(DT[t] - leaf_cases('B.1.1') - leaf_cases('B.1.2')) for t in TOOLS))
m('OpAxisAlone', L([f'{NAME[t]} {len(DT[t] & OP24)}' for t in sorted(TOOLS, key=lambda t: -len(DT[t] & OP24))[:2]])); m('OpAxisOthersMax', sorted(len(DT[t] & OP24) for t in TOOLS)[-3])
# ---- composition of the benchmark ----
MAN = [r for r in csv.DictReader(open(os.path.join(ROOT, 'benchmark', 'manifest.csv'))) if r['in_primary_evaluation'] == 'yes']
m('PairsFromRules', sum(1 for r in MAN if r['origin'])); m('PairsFromTaxonomy', sum(1 for r in MAN if not r['origin']))
m('PairsSmallChange', sum(1 for r in MAN if int(r['diff_lines']) <= 2))

# ---- LLMs against detectors ----
llm_means = {s_: mean_count(s_, set(CASES)) for s_ in LLMS}
m('LLMMinMean', fmt(min(llm_means.values()))); m('LLMMinName', NAME[min(llm_means, key=llm_means.get)])
above_union = [s_ for s_ in LLMS if llm_means[s_] > len(DET)]
m('NLLMAboveUnion', len(above_union)); m('NLLM', len(LLMS))
m('LLMBelowUnion', L([NAME[s_] + ' (' + fmt(llm_means[s_]) + ')' for s_ in LLMS if s_ not in above_union]))
deleg = {c for c in CASES if INFO[c]['operation'] == 'delegatecall'}
dl = collections.Counter(ROW[(s_, r, c)]['strict'] for s_ in LLMS for r in RUNS[s_] for c in deleg if (s_, r, c) in ROW)
other = collections.Counter(ROW[(s_, r, c)]['strict'] for s_ in LLMS for r in RUNS[s_] for c in set(CASES) - deleg if (s_, r, c) in ROW)
m('LLMDelegBoth', dl['B']); m('LLMDelegTotal', sum(dl.values())); m('LLMOtherBothPct', f"{100 * other['B'] / sum(other.values()):.0f}\\%")
m('LLMDelegBothPct', f"{100 * dl['B'] / sum(dl.values()):.0f}\\%")
m('SlitherBoth', sum(1 for c in CASES if ROW[('slither', '1', c)]['strict'] == 'B'))
for key, s_ in (('Trust', BIN[0]), ('Evu', BIN[1])):
    m(key + 'Both', f"{statistics.mean(sum(1 for c in CASES if ROW.get((s_, r, c), {}).get('strict') == 'B') for r in RUNS[s_]):.0f}")
m('BinD', L([fmt(mean_count(s, set(CASES))) for s in BIN]))
# ---- LLM details used in the text: range between repetitions, failed pairs, reports on corrected versions ----
for key, s_ in (('Gpt', LLMS[0]), ('Glm', LLMS[3])):
    tot = [len(dist(s_, r)) for r in RUNS[s_]]; m(key + 'RunMin', min(tot)); m(key + 'RunMax', max(tot))
failed = {s_: sum(1 for r in RUNS[s_] for c in CASES if ROW[(s_, r, c)]['strict'] in BAD) for s_ in LLMS}
assert all(n == 0 for s_, n in failed.items() if s_ != LLMS[3]), failed  # the text names GLM only
m('GlmFailed', failed[LLMS[3]]); m('GlmRunPairs', len(RUNS[LLMS[3]]) * len(CASES))
m('LLMDelegDistPct', f"{100 * dl['D'] / sum(dl.values()):.0f}\\%")
m('LLMDelegBothAuth', sum(1 for s_ in LLMS for r in RUNS[s_] if ROW[(s_, r, 'B12_15')]['strict'] == 'B'))
flagged = [c for s_ in LLMS for r in RUNS[s_] for c in CASES if ROW[(s_, r, c)]['safe'] == 'E']
m('LLMCorrFlagged', len(flagged)); m('LLMCorrFlaggedInit', sum(1 for c in flagged if INFO[c]['leaf'].startswith('B.4')))

# ---- coverage heatmap (blue scale, white text on dark cells) ----
def shade(v, n, txt, scale=70):
    sh = int(round(scale * v / n)) if n else 0
    return f'\\cellcolor{{darkgreen!{sh}}}{txt}' if sh else txt
def done(t, cs): return sum(1 for c in cs if ROW.get((t, '1', c), {}).get('strict') in ('D', 'B', 'S', 'N'))
def cell(v, n, grey=False, comp=None):
    if grey: return '\\cellcolor{black!12}{\\color{black!45}--}'
    if comp == 0: return '{\\color{black!45}n/a}'
    return shade(v, n, fmt(v) + ('$^{*}$' if comp is not None and comp < n else ''))
rows = []
for lf in LEAVES:
    cs = leaf_cases(lf); n = len(cs)
    r = [f'{lf} {LEAFNAME[lf]}', str(n)] + [cell(len(dist(t, "1") & cs), n, norule(t, cs), done(t, cs)) for t in TOOLS] + [cell(len(DET & cs), n)]
    r += [cell(mean_count(s, cs), n) for s in LLMS]
    rows.append(' & '.join(r) + ' \\\\')
rows.append('\\midrule')
rows.append(' & '.join(['Subcategories', str(len(LEAVES))] + [str(nleaves(dist(t, '1'))) for t in TOOLS] + [f'\\textbf{{{nleaves(DET)}}}'] +
                       [str(nleaves(some(s))) for s in LLMS]) + ' \\\\')
rows.append(' & '.join(['Pairs', str(len(CASES))] + [str(len(dist(t, '1'))) for t in TOOLS] + [f'\\textbf{{{len(DET)}}}'] +
                       [fmt(mean_count(s, set(CASES))) for s in LLMS]) + ' \\\\')
COVROWS = '\n'.join(rows)

# ---- operations (controlled axis), ordered by the guard evidence in the corpus ----
_GOP = {'selfdestruct_name_only': 'selfdestruct', 'role_management_name_only': 'role management', 'state_write': 'state write',
        'transfer_or_send_name_only': 'transfer/send', 'call_with_value_option': 'call with value'}
G = {_GOP.get(r['category'], r['category']): 100 * int(r['guarded_only']) / int(r['total'])
     for r in csv.DictReader(open(os.path.join(ROOT, 'results', 'empirical', 'operation_aggregates.csv')))
     if (r['mode'], r['phase'], r['unit'], r['evidence'], r['policy']) == ('combined', 'runtime', 'pair', 'all_evidence', 'all')}
OPLABEL = {'transfer/send': '\\texttt{transfer}/\\texttt{send}', 'state write': 'configuration write'}
lab = lambda o: OPLABEL.get(o, o)
lv = collections.defaultdict(dict)
for c in CASES:
    axes = INFO[c]['controlled_axis'].split(';')
    for ax in ('operation', 'mechanism'):
        if ax in axes: lv[(ax, INFO[c]['axis_level'])][INFO[c]['leaf']] = c
def nd(c): return sum(1 for t in TOOLS if c in dist(t, '1'))
def nl(c): return sum(frac(s, c) for s in LLMS)
def dcell(k): return f'\\cellcolor{{darkgreen!{int(round(70 * k / len(TOOLS)))}}}{k}' if k else '0'  # full shade = all 9 detectors
def lcell(k): return f'\\cellcolor{{darkgreen!{int(round(70 * k / len(LLMS)))}}}{fmt(k)}' if k else '0'  # full shade = all 5 LLMs
POPN = collections.Counter(INFO[c]['operation'] for c in CASES)
oprows = []; op_det_none = []; op_llm_share = {}
for op in sorted(G, key=lambda o: -G[o]):
    d = lv[('operation', op)]; a, b = d['B.1.1'], d['B.1.2']
    if nd(a) == 0 and nd(b) == 0: op_det_none.append(op)
    op_llm_share[op] = (nl(a) + nl(b)) / (2 * len(LLMS))
    oprows.append(f'{lab(op)} & {Decimal(str(G[op])).quantize(Decimal("0.1"), ROUND_HALF_UP)} & {dcell(nd(a))} & {dcell(nd(b))} & {lcell(nl(a))} & {lcell(nl(b))} \\\\')
OPROWS = '\n'.join(oprows)
m('OpsNoDetector', L([lab(o) for o in op_det_none])); m('NOpsNoDetector', len(op_det_none))
m('OpsDistDet', sum(1 for o in G for c in lv[('operation', o)].values() if nd(c) > 0))
weak = sorted(op_llm_share, key=lambda o: op_llm_share[o])[:2]
m('OpsLLMWeak', L([lab(o) for o in weak])); m('OpsLLMWeakShare', L([f'{100 * op_llm_share[o]:.0f}\\%' for o in weak]))
ten = [c for o in op_det_none for c in lv[('operation', o)].values()]
m('NTen', len(ten)); m('TenAllConsistent', L([SHORT[s] for s in LLMS if all(c in consistent(s) for c in ten)]))
pop_ops = collections.defaultdict(set)
for c in CASES: pop_ops[INFO[c]['operation']].add(c)
m('MintPop', f"{len(DET & pop_ops['mint'])} of {len(pop_ops['mint'])}"); m('RolePop', f"{len(DET & pop_ops['role management'])} of {len(pop_ops['role management'])}")
m('PausePop', len(DET & (pop_ops['pause'] | pop_ops['unpause']))); m('PausePopN', len(pop_ops['pause'] | pop_ops['unpause']))
m('UpgradePop', f"{len(DET & pop_ops['upgrade'])} of {len(pop_ops['upgrade'])}"); m('PausePopDist', len(DET & (pop_ops['pause'] | pop_ops['unpause'])))
m('EtherRec', len(detrec(pop_ops['transfer/send']))); m('EtherDist', len(DET & pop_ops['transfer/send'])); m('EtherN', len(pop_ops['transfer/send']))

MECH = {'transfer/send': 'owner, \\texttt{require} (reference)', 'owner via custom modifier': 'owner, custom modifier',
        'owner via OpenZeppelin Ownable': 'owner, OpenZeppelin \\texttt{Ownable}', 'whitelist': 'allowlist', 'custom role': 'custom role mapping',
        'OpenZeppelin AccessControl': 'OpenZeppelin \\texttt{AccessControl}', 'internal predicate': 'internal predicate',
        'external predicate': 'external authority', 'composite owner or operator': 'owner or operator', 'on behalf of an account': 'on behalf of an account'}
mrows = []; mech_b12_none = []; mech_cases = []; mech_b11 = []; mech_b12 = []
for k, labl in MECH.items():
    d = lv[('mechanism', k)]; a, b = d.get('B.1.1'), d.get('B.1.2')
    mech_cases += [x for x in (a, b) if x]; mech_b11 += [a] if a else []; mech_b12 += [b] if b else []
    if b and nd(b) == 0: mech_b12_none.append(labl)
    mrows.append(f'{labl} & {dcell(nd(a)) if a else ""} & {dcell(nd(b)) if b else "--"} & {lcell(nl(a)) if a else ""} & {lcell(nl(b)) if b else "--"} \\\\')
MECHROWS = '\n'.join(mrows)
m('NMechPairs', len(mech_cases)); m('MechDetRec', len(detrec(set(mech_cases)))); m('MechDetDist', len(DET & set(mech_cases)))
m('MechBOneDist', f"{len(DET & set(mech_b11))} of {len(mech_b11)}"); m('MechBTwoDist', f"{len(DET & set(mech_b12))} of {len(mech_b12)}")
m('NMechBTwoNoDetector', len(mech_b12_none)); m('NMechBTwo', len(mech_b12))
m('MechLLMAll', L([SHORT[s] for s in LLMS if all(c in consistent(s) for c in mech_cases)]))
ERR = {'comparison without require': 'comparison not enforced', 'result stored and never checked': 'result stored, never checked',
       'disjunct not involving the caller': 'disjunct not involving the caller', 'caller validity instead of authorization': 'caller validity instead of authorization'}
erows = []; err_cases = []
for c in CASES:
    if 'error' in INFO[c]['controlled_axis'].split(';') and INFO[c]['axis_level'] in ERR:
        err_cases.append(c); erows.append(f'{ERR[INFO[c]["axis_level"]]} & \\multicolumn{{2}}{{c|}}{{{dcell(nd(c))}}} & \\multicolumn{{2}}{{c}}{{{lcell(nl(c))}}} \\\\')
ERRROWS = '\n'.join(sorted(erows))
b12 = leaf_cases('B.1.2'); m('BTwoPairs', len(b12)); m('BTwoMythril', len(dist('mythril', '1') & b12))
others = sorted(((len(dist(t, '1') & b12), t) for t in TOOLS if t != 'mythril'), reverse=True)
m('BTwoNext', L([f'{NAME[t]} {k}' for k, t in others[:2]]))
pred = {c for c in CASES if INFO[c]['defect_type'] == 'predicate'}
m('PredPairs', len(pred)); m('PredMythril', len(dist('mythril', '1') & pred)); m('PredDet', len(DET & pred))

# ---- Partial, other leaves, compositional ----
b5 = leaf_cases('B.5')
m('GptBFiveE', fmt(mean_count(g, b5))); m('GptBFiveEP', fmt(mean_count(g, b5, 'relaxed'))); m('BFivePairs', len(b5))
m('DetExactPartialUnion', len(set().union(*[dist(t, '1', 'relaxed') for t in TOOLS])))
ol = [f for f in F if f['family'] == 'tool' and f['label'] == 'other leaf' and f['case'] in CASES]
m('OtherLeafDet', len(ol)); m('OtherLeafSmartCheck', sum(1 for f in ol if f['scorer'] == 'smartcheck'))
comp_d = [s for s in TOOLS + LLMS if RUNS[s] and any(ROW.get((s, r, 'B61_01'), {}).get('strict') == 'D' for r in RUNS[s])]
comp_b = [s for s in LLMS if RUNS[s] and all(ROW.get((s, r, 'B61_01'), {}).get('strict') == 'B' for r in RUNS[s])]
comp_all = [s for s in LLMS if all(ROW.get((s, r, 'B61_01'), {}).get('strict') == 'D' for r in RUNS[s])]
m('CompDet', L([NAME[s] for s in comp_d if s in TOOLS])); m('CompAll', L([SHORT[s] for s in comp_all]))
m('CompD', L([NAME[s] for s in comp_d])); m('CompB', L([NAME[s] for s in comp_b]))


# ---- how pairs are missed: neither vs both (approach-pair-repetition combinations, usable only) ----
def outcount(ss, k): return sum(sum(1 for c in CASES if ROW.get((s_, r, c), {}).get('strict') == k) for s_ in ss for r in RUNS[s_])
for key, ss in (('Det', TOOLS), ('LLM', LLMS)):
    for k, nm in (('D', 'Dist'), ('B', 'Both'), ('S', 'CorrOnly'), ('N', 'Neither')): m(key + 'Sum' + nm, outcount(ss, k))
# ---- effect of accepting Partial findings ----
up = [s_ for s_ in TOOLS + LLMS if mean_count(s_, set(CASES), 'relaxed') > mean_count(s_, set(CASES))]
down = [s_ for s_ in TOOLS + LLMS if mean_count(s_, set(CASES), 'relaxed') < mean_count(s_, set(CASES))]
m('PartialUp', L([f"{NAME[x]} ({fmt(mean_count(x, set(CASES)))} to {fmt(mean_count(x, set(CASES), 'relaxed'))})" for x in up]))
m('PartialDown', L([f"{NAME[x]} ({fmt(mean_count(x, set(CASES)))} to {fmt(mean_count(x, set(CASES), 'relaxed'))})" for x in down]))

# ---- metrics (complementary) ----
def counts(s, run, cs):
    tp = fp = fn = 0
    for c in cs:
        r = ROW.get((s, run, c))
        if not r or r['vul'] in BAD or r['safe'] in BAD or r['strict'] in BAD: continue
        v = r['vul'] in ('E', 'vulnerable'); w = r['safe'] in ('E', 'vulnerable'); tp += v; fn += not v; fp += w
    return tp, fp, fn
def prf(tp, fp, fn):
    p = tp / (tp + fp) if tp + fp else 0.0; r = tp / (tp + fn) if tp + fn else 0.0
    return [p, r, 2 * p * r / (p + r) if p + r else 0.0]
def metr(s, run):
    tp, fp, fn = counts(s, run, CASES)
    per = [prf(*counts(s, run, leaf_cases(lf))) for lf in LEAVES if sum(counts(s, run, leaf_cases(lf)))]
    return dict(n=tp + fn, mi=prf(tp, fp, fn), ma=[statistics.mean(x[i] for x in per) for i in range(3)] if per else [0, 0, 0])
PERF = {s: [metr(s, r) for r in RUNS[s]] for s in TOOLS + LLMS + BIN if RUNS[s]}
def mean(s, k, i): return statistics.mean(x[k][i] for x in PERF[s])
def covers_all(s): return all(sum(counts(s, r, leaf_cases(lf))) for r in RUNS[s] for lf in LEAVES)
prow = []
for grp, ss in (('Detectors', TOOLS), ('LLMs', LLMS), ('Binary', BIN)):
    ss = [x for x in ss if x in PERF]
    if prow: prow.append('\\midrule')
    for i_, s in enumerate(ss):
        rs = RUNS[s]
        cnt = {k: statistics.mean(sum(1 for c in CASES if ROW.get((s, r, c), {}).get('strict') == k) for r in rs) for k in 'DBSN'}
        n = statistics.mean(x['n'] for x in PERF[s]); mark = '$^{*}$' if n < len(CASES) else ''
        head = f'\\multirow{{{len(ss)}}}{{*}}{{\\rotatebox{{90}}{{\\scriptsize {grp}}}}}' if i_ == 0 else ''
        prow.append(f"{head} & {NAME[s]}{mark} & {fmt(n)} & \\textbf{{{fmt(cnt['D'])}}} & {fmt(cnt['B'])} & {fmt(cnt['S'])} & {fmt(cnt['N'])} & " +
                    ' & '.join(f'{mean(s, "ma", i):.2f}' if covers_all(s) else '--' for i in range(3)) + ' \\\\')
PERFROWS = '\n'.join(prow)
full = [t for t in TOOLS if PERF[t][0]['n'] == len(CASES)]
m('DetMaxRecall', f"{max(mean(t, 'mi', 1) for t in full):.2f}")
m('GptFOneMicro', f"{mean(g, 'mi', 2):.2f}"); m('GptFOneMacro', f"{mean(g, 'ma', 2):.2f}")
m('LLMFOneMacroMin', f"{min(mean(s, 'ma', 2) for s in LLMS):.2f}"); m('LLMFOneMacroMax', f"{max(mean(s, 'ma', 2) for s in LLMS):.2f}")
m('LLMFOneLowerAll', 'every' if all(mean(s, 'ma', 2) < mean(s, 'mi', 2) for s in LLMS) else 'most')
m('BinPrecision', f"{statistics.mean(mean(s, 'mi', 0) for s in BIN):.2f}")
spread = max(max(x['mi'][2] for x in PERF[s]) - min(x['mi'][2] for x in PERF[s]) for s in LLMS if len(PERF[s]) > 1)
m('MaxFOneSpread', f'{spread:.2f}')
m('StabilityText', L([(f'{SHORT[s]} distinguishes {len(consistent(s))} pairs in every repetition and {len(some(s) - consistent(s))} in only some'
                       if i == 0 else f'{SHORT[s]} {len(consistent(s))} and {len(some(s) - consistent(s))}') for i, s in enumerate(LLMS)]))
for key, s_ in (('gpt', LLMS[0]), ('qwen', LLMS[1]), ('nemotron', LLMS[2]), ('glm', LLMS[3]), ('hkt', LLMS[4])):
    m('Reps' + key, len(RUNS[s_]))


# ---- all kept detector rules (methodology table) ----
PROPNAME = {'arbitrary-from': 'tokens moved from an arbitrary owner', 'bypassable-modifier': 'guard satisfiable by any caller',
    'caller-chosen-call-target-and-data': 'caller-chosen call target and data', 'caller-chosen-delegatecall-destination': 'caller-chosen delegated-call target',
    'ignored-return-value': 'ignored result of a check or call', 'loop-over-growing-collection': 'loop over a growing collection',
    'missing-visibility-specifier': 'missing visibility specifier', 'never-written-variable': 'guard variable never written',
    'packed-encoding-collision': 'ambiguous packed encoding', 'proxy-storage-collision': 'proxy storage collision',
    'public-internal-routine': 'internal routine exposed', 'statement-without-effect': 'check not enforced',
    'tx-origin-authorization': 'authorization by \\texttt{tx.origin}', 'tx-origin-use': 'identity from \\texttt{tx.origin}',
    'unapplied-modifier': 'modifier not applied', 'unauthorized-allowance-grant': 'unauthorized allowance grant',
    'unauthorized-burn': 'unauthorized burn', 'unauthorized-critical-call': 'unauthorized critical call',
    'unauthorized-ether-transfer': 'unauthorized Ether transfer', 'unauthorized-nft-transfer': 'unauthorized NFT transfer',
    'unauthorized-oracle-update': 'unauthorized oracle update', 'unauthorized-ownership-transfer': 'unauthorized ownership transfer',
    'unauthorized-selfdestruct': 'unauthorized contract destruction', 'unauthorized-token-sweep': 'unauthorized token sweep',
    'unauthorized-write-to-authorization-state': 'unauthorized change of authorization state', 'unprotected-callback': 'unprotected callback',
    'unprotected-initializer': 'unprotected initializer', 'unvalidated-context-identity': 'unvalidated caller context',
    'wrong-allowance-pair': 'allowance of the wrong pair'}
TOOLNAME = {**NAME, 'ccc': 'CCC'}
EVAL = HERE
KEPT = list(csv.DictReader(open(os.path.join(EVAL, 'rules', 'table9_filtered.csv'))))
RPROP = {(r['tool'], r['rule']): r for r in csv.DictReader(open(os.path.join(EVAL, 'spec', 'rule_properties.csv')))}
def leaves_txt(ls):
    key = lambda x: [int(t) for t in x.replace('B.', '').split('.')]
    ls = sorted(set(ls.split(';')), key=key)
    groups = collections.OrderedDict()
    for x in ls: groups.setdefault(x.rsplit('.', 1)[0] if x.count('.') == 2 else x, []).append(x)
    out = []
    for g_, xs in groups.items():
        if len(xs) == 1: out.append(xs[0])
        else:
            nums = [int(x.rsplit('.', 1)[1]) for x in xs]
            out.append(f'{g_}.{nums[0]}--{nums[-1]}' if nums == list(range(nums[0], nums[-1] + 1)) else ', '.join(xs))
    return ', '.join(out)
SHORTRULE = {'Non constructor function insufficiently restricts writes to to access control variables': 'unrestricted AC-variable write',
             'Operation may lead to a denial of essential contract function.': 'denial of essential function'}
order = ['slither', 'mythril', 'aderyn', 'wake', 'semgrep', 'achecker', 'solhint', 'smartcheck', 'somo', 'ccc']
# one row per rule, for the longtable in the appendix
longrows = []
for t_ in order:
    rs = sorted([r for r in KEPT if r['tool'] == t_], key=lambda r: (RPROP.get((r['tool'], r['rule']), {}).get('property', 'zz'), r['rule']))
    if longrows: longrows.append('\\addlinespace[2pt]')
    for i_, r in enumerate(rs):
        rp = RPROP.get((r['tool'], r['rule']))
        prop = PROPNAME[rp['property']] if rp else '\\textit{not scored (needs source annotations)}'
        lv_ = leaves_txt(rp['leaves']) if rp else ''
        rname = SHORTRULE.get(r['rule'], r['rule'])
        rule = rname.replace('_', '\\_\\allowbreak{}').replace('-', '-\\allowbreak{}')
        rule = rule if r['tool'] == 'ccc' or r['rule'].startswith('SWC-') else '\\texttt{' + rule + '}'
        longrows.append(f"{TOOLNAME[t_] if i_ == 0 else ''} & {rule} & {prop} & {lv_} & {'yes' if r['exploitable_alone'] == 'yes' else 'conditional'} \\\\")
RULEROWSLONG = '\n'.join(longrows)
m('NKeptRules', len(KEPT)); m('NKeptAlone', sum(1 for r in KEPT if r['exploitable_alone'] == 'yes'))

# ---- plain text output ----
def plain(cell):
    cell = re.sub(r'\\(?:cellcolor|color|rotatebox|scriptsize)(?:\{[^{}]*\})?|\\multirow\{\d+\}\{\*\}|\\multicolumn\{\d+\}\{[^{}]*(?:\{\})?[^{}]*\}|\\allowbreak\{\}', '', cell)
    cell = re.sub(r'\\(?:texttt|textbf|textit|emph|code)', '', cell).replace('$^{*}$', '*').replace('\\_', '_').replace('\\%', '%')
    return re.sub(r'\s+', ' ', cell.replace('{', '').replace('}', '')).strip()
def table(rows):
    rows = [r for r in rows.split('\n') if '&' in r]
    return [[plain(c) for c in r.rstrip().removesuffix('\\\\').split('&')] for r in rows]
out = {'tables': {'tab:coverage': table(COVROWS), 'tab:operations': table(OPROWS), 'tab:mechanisms': table(MECHROWS + '\n' + ERRROWS),
                  'tab:performance': [r[1:] for r in table(PERFROWS)], 'tab:app-rules': table(RULEROWSLONG)},
       'text': {k: plain(str(v)) for k, v in M.items()}}
json.dump(out, open(os.path.join(ROOT, 'results', 'paper_detection.json'), 'w'), indent=1, ensure_ascii=False)
print(sum(map(len, out['tables'].values())), 'table rows and', len(M), 'numbers -> results/paper_detection.json')
