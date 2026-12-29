"""Counts of the error analysis (Section 8.3): why the false alarms fail and what the models report on the defects they miss.
The classes were assigned by reading each finding and are stored in evaluation/annotation/error_false_alarms.csv (every
Exact finding on a corrected version) and error_missed_sample.csv (a random sample of 80 missed vulnerable versions with
findings at a relevant location that state no access control property). The script recomputes both populations from the
scoring, checks that the classified findings belong to them and writes results/paper_errors.json.

False alarms: flag (a consumed initialization flag is overlooked), pattern (a risky construct is reported despite its
restriction), trust (the decision of another contract is distrusted), denied (an existing check on the caller is denied), other.
Missed defects: generic (only weaknesses unrelated to the defect), vague (a remark on access control that does not state the
defect), consequence (the defective code is noticed, its consequence misjudged).

It also counts how often the four general-purpose models, asked to state for each finding whether it concerns access control,
answer no for an Exact finding on a vulnerable version. This answer does not affect the scoring."""
import collections, csv, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, 'llm'))
import responses
read = lambda *p: list(csv.DictReader(open(os.path.join(*p))))
MODELS = {'openai_gpt-oss-120b', 'qwen_qwen3.8-27b', 'ollama_nemotron-3-nano_30b', 'ollama_glm-4.7-flash_q4_K_M', 'hkt-vul-deepseek-r1-8b'}
findings = collections.defaultdict(list)
for f in read(ROOT, 'results', 'scoring', 'finding_results.csv'):
    if f['scorer'] in MODELS: findings[f['scorer'], f['run'], f['input_id']].append(f)
alarms, missed, silent = collections.Counter(), collections.Counter(), set()
for r in read(ROOT, 'results', 'scoring', 'pair_results.csv'):
    if r['population'] != 'yes' or r['scorer'] not in MODELS: continue
    k = r['scorer'], r['run'], r['case']
    if r['safe'] == 'E': alarms.update((*k, f['property']) for f in findings[(*k[:2], k[2] + '_safe')] if f['label'] == 'E')
    if r['strict'] in ('N', 'S'):
        found = findings[(*k[:2], k[2] + '_vul')]; here = [f for f in found if f['reason'] != 'not at a relevant location']
        kind = ('no finding' if not found else 'only other functions' if not here else
                'related property' if any(f['label'] in ('P', 'other leaf') for f in here) else 'no access control property')
        missed[kind] += 1
        if kind == 'no access control property': silent.add(k)
A = read(HERE, 'annotation', 'error_false_alarms.csv'); B = read(HERE, 'annotation', 'error_missed_sample.csv')
assert collections.Counter((r['model'], r['run'], r['case'], r['property']) for r in A) == alarms, 'the false alarms changed: classify the new ones'
assert all((r['model'], r['run'], r['case']) in silent for r in B), 'the sample is no longer drawn from the missed versions'
a, b = (collections.Counter(r['class'] for r in x) for x in (A, B))
text = {'false alarms': len(A), **{f'false alarms, {k}': v for k, v in a.items()},
        'false alarms, denied, HKT-SmartAudit': sum(r['class'] == 'denied' and r['model'].startswith('hkt') for r in A),
        'missed': sum(missed.values()), **{f'missed, {k}': v for k, v in missed.items()},
        'missed, relevant function': missed['related property'] + missed['no access control property'],
        'missed sample': len(B), **{f'missed sample, {k}': v for k, v in b.items()}}
# the access_control field of the general-purpose models
primary = {r['case']: r['leaf'] for r in read(ROOT, 'results', 'scoring', 'pair_results.csv') if r['population'] == 'yes'}
answers = {}
for model in sorted(MODELS):
    if model.startswith('hkt'): continue  # its prompt has no such field
    for run in (1, 2, 3):
        done = set()
        for iid, record in responses.read(model, run):
            if iid in done or record.get('findings') is None: continue
            done.add(iid)
            for i, x in enumerate(record['findings'], 1): answers[model, str(run), iid, str(i)] = x.get('access_control')
marks, by_pair = collections.defaultdict(collections.Counter), collections.defaultdict(set)
for (model, run, iid), fs in findings.items():
    for f in fs:
        if model.startswith('hkt') or f['version'] != 'vul' or f['label'] != 'E' or f['case'] not in primary: continue
        mark = answers[model, run, iid, f['finding']]; leaf = primary[f['case']]
        for group in ('all', 'guards' if leaf.startswith('B.1.') else leaf): marks[group][mark] += 1
        by_pair[f['case']].add(mark)
share = lambda g: f"{marks[g][False]} of {sum(marks[g].values()):,}"
text.update({'exact, not marked as access control': share('all'), 'exact, not marked, guards': share('guards'),
             **{f'exact, not marked, {g}': share(g) for g in ('B.5', 'B.6.3', 'B.7')},
             'pairs marked both ways': sum({True, False} <= v for v in by_pair.values())})
json.dump({'tables': {}, 'text': {k: str(v) for k, v in text.items()}}, open(os.path.join(ROOT, 'results', 'paper_errors.json'), 'w'), indent=1)
print(len(text), 'numbers -> results/paper_errors.json')
