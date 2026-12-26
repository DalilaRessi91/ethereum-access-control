"""One row per (scorer, repetition, case) with the pair outcome, from the frozen scoring of evaluation/score.py.
Detectors have one execution. LLM findings take their property from evaluation/spec/llm_properties.csv; a repetition
of a model contributes the cases where both versions have a valid response. HKT-SmartAudit findings come from
results/derived/llm_findings.csv (run llm_findings.py first). TrustLLM and EVuLLM give a binary label: they get a
pair outcome only (vulnerable labelled vulnerable = hit). Inputs listed in results/derived/llm_no_response.csv are
failed analyses.
Output: results/scoring/pair_results.csv."""
import sys, os, csv, json, glob, re, collections
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.argv = ['x']; sys.path.insert(0, HERE)
import score as S
import responses

FINDINGS = os.path.join(ROOT, 'results', 'derived', 'llm_findings.csv')
OUT = os.path.join(ROOT, 'results', 'scoring')
TOOLS = ['slither', 'mythril', 'aderyn', 'wake', 'semgrep', 'achecker', 'solhint', 'smartcheck', 'somo', 'mando', 'ccc']
LLMS = {'openai_gpt-oss-120b': 'gpt-oss-120b', 'qwen_qwen3.8-27b': 'Qwen3.8-27B', 'ollama_nemotron-3-nano_30b': 'Nemotron-3-nano 30B',
        'ollama_glm-4.7-flash_q4_K_M': 'GLM-4.7-flash', 'hkt-vul-deepseek-r1-8b': 'HKT-SmartAudit 8B'}
BINARY = {'evullm-trustllm': 'TrustLLM 7B', 'evullm-evullm': 'EVuLLM d200 7B'}
VOC = {}
for prop, leaves in S.RULES.values(): VOC.setdefault(prop, set()).update(leaves)
for r in S.read('llm_vocabulary.csv'): VOC.setdefault(r['property'], set()).update(r['leaves'].split(';'))
MAN = {r['case_id']: r for r in csv.DictReader(open(os.path.join(ROOT, 'benchmark', 'manifest.csv')))}
TOOLS_WITH = {}
for (tool, _), (prop, _) in S.RULES.items(): TOOLS_WITH.setdefault(tool, set()).add(prop)

def defect_type(case):
    tags = re.findall(r'\[([a-z ]+)\]', MAN[case]['description'])
    return next((t for t in tags if t in ('predicate', 'unenforced outcome', 'authorization source')), '')

def label_finding(f):
    cid, kind = S.split_input(f['input_id'])
    if f['property'] in ('none', 'not-at-relevant-location'): return 'N'
    return S.label(S.CASES[cid], kind, f['property'], f['leaves'], f['function'], f['line'], f['input_id'])[0]

def outcome(v, s, hit):
    for bad in ('error', 'incomplete', 'unannotated', 'missing'):
        if bad in (v, s): return bad
    return {(1, 0): 'D', (1, 1): 'B', (0, 1): 'S', (0, 0): 'N'}[(int(v in hit), int(s in hit))]

def pairs_from(scorer, family, run, findings, status, raw_ref):
    lab = collections.defaultdict(set)
    for f in findings:
        if S.split_input(f['input_id'])[0] not in S.CASES: continue  # workshop examples
        lab[f['input_id']].add('unannotated' if f['property'] == 'unannotated' else label_finding(f))
    def il(iid):
        st = status.get(iid, 'missing')
        if st != 'ok': return st
        ls = lab.get(iid, set())
        return 'unannotated' if 'unannotated' in ls else 'E' if 'E' in ls else 'P' if 'P' in ls else 'N'
    rows = []
    for cid, c in S.CASES.items():
        v, s = il(f'{cid}_vul'), il(f'{cid}_safe')
        if family == 'llm' and (v == 'missing' or s == 'missing'): continue
        strict, relaxed = outcome(v, s, {'E'}), outcome(v, s, {'E', 'P'})
        situation = ''
        if family == 'tool':
            situation = {'D': 'detected', 'B': 'not discriminated', 'S': 'safe only'}.get(strict, strict)
            if strict == 'N':
                situation = ('no exact rule' if not (c['exact'] & TOOLS_WITH.get(scorer, set())) else
                             'exact rule not applicable to the form' if (scorer, cid) in S.MISMATCH else 'missed')
        rows.append(dict(scorer=scorer, family=family, run=run, case=cid, **case_cols(cid), vul=v, safe=s, strict=strict, relaxed=relaxed,
                         situation=situation, raw_vul=raw_ref(f'{cid}_vul'), raw_safe=raw_ref(f'{cid}_safe')))
    return rows

def case_cols(cid):
    m, c = MAN[cid], S.CASES[cid]
    return dict(leaf=c['scoring_leaf'], population=c['population'], operation=m['operation'], guard_form=m['safe_guard_form'],
                controlled_axis=m['controlled_axis'], axis_level=m['axis_level'], defect_type=defect_type(cid))

rows, notes = [], collections.Counter()
# detectors
tf, ts = S.tool_findings()
for t in TOOLS:
    st = {i: v for (tt, i), v in ts.items() if tt == t}
    if not st: continue
    rows += pairs_from(t, 'tool', 1, [f for f in tf if f['scorer'] == t], st, lambda i, t=t: f'results/raw/{"smartbugs" if t in ("mando", "ccc") else t}.tar.xz')
# general-purpose LLMs (structured JSON)
for m in [x for x in LLMS if x != 'hkt-vul-deepseek-r1-8b']:
    for run in (1, 2, 3):
        f, st = S.llm_findings(m, run, VOC)
        st = {i: v for (_, i), v in st.items()}
        if not st: continue
        # inputs without a valid response are failed analyses; a response that arrives later takes precedence
        for r in csv.DictReader(open(os.path.join(ROOT, 'results', 'derived', 'llm_no_response.csv'))):
            if r['model'] == m and int(r['run']) == run: st.setdefault(r['input_id'], 'error')
        notes[(m, run, 'errors')] += sum(1 for v in st.values() if v != 'ok')
        rows += pairs_from(m, 'llm', run, f, st, lambda i, m=m, run=run: f'results/raw/llm/{m}__r{run}.jsonl')
# HKT (prose): findings at relevant locations from results/derived/llm_findings.csv, properties from the spec file
ann = {(r['model'], r['run'], r['input_id'], r['finding']): r['property'] for r in csv.DictReader(open(os.path.join(S.SPEC, 'llm_properties.csv')))}
H = 'hkt-vul-deepseek-r1-8b'
for run in (1, 2, 3):
    done = {i for i, _ in responses.read(f'finetuned_{H}', run)}
    if not done: continue
    fs = []
    for r in csv.DictReader(open(FINDINGS)):
        if r['model'] == H and r['run'] == str(run):
            prop = ann.get((H, str(run), r['input_id'], r['finding_id'].split('|')[-1]), 'unannotated')
            fs.append(dict(input_id=r['input_id'], property=prop, leaves=VOC.get(prop, set()), function=r['function'], line=''))
    rows += pairs_from(H, 'llm', run, fs, {i: 'ok' for i in done}, lambda i, run=run: f'results/raw/llm/finetuned_{H}__r{run}.jsonl')
# binary fine-tuned detectors
for m in BINARY:
    for run in (1, 2, 3):
        lab = {}
        for iid, d in responses.read(f'finetuned_{m}', run):
            lab[iid] = d.get('label')
        if not lab: continue
        for cid in S.CASES:
            v, s = lab.get(f'{cid}_vul', 'missing'), lab.get(f'{cid}_safe', 'missing')
            if 'missing' in (v, s): continue
            conv = lambda x: 'error' if x is None else 'E' if x == 'vulnerable' else 'N'
            o = outcome(conv(v), conv(s), {'E'})
            rows.append(dict(scorer=m, family='binary', run=run, case=cid, **case_cols(cid), vul=v or 'error', safe=s or 'error',
                             strict=o, relaxed=o, situation='', raw_vul=f'results/raw/llm/finetuned_{m}__r{run}.jsonl',
                             raw_safe=f'results/raw/llm/finetuned_{m}__r{run}.jsonl'))

os.makedirs(OUT, exist_ok=True)
with open(os.path.join(OUT, 'pair_results.csv'), 'w', newline='') as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator='\n'); w.writeheader(); w.writerows(rows)
print(len(rows), 'rows ->', os.path.relpath(os.path.join(OUT, 'pair_results.csv'), ROOT))
