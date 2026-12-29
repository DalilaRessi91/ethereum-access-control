"""Compare the final annotation (evaluation/spec/llm_properties.csv) with the blind second annotation
(evaluation/annotation/second_annotation.csv) on every LLM finding at a relevant location
(results/derived/llm_findings.csv). Reports the share of findings with the same property and, per model and
repetition, the distinguished pairs (Exact) under each annotation. Output: results/annotation_agreement.md
and results/paper_agreement.json (the numbers quoted in the paper)."""
import sys, os, csv, json, collections
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.argv = ['x']; sys.path.insert(0, HERE)
import score as S
VOC = {}
for prop, leaves in S.RULES.values(): VOC.setdefault(prop, set()).update(leaves)
for r in S.read('llm_vocabulary.csv'): VOC.setdefault(r['property'], set()).update(r['leaves'].split(';'))
F = {r['finding_id']: r for r in csv.DictReader(open(os.path.join(ROOT, 'results', 'derived', 'llm_findings.csv')))}
A1 = {f"{r['model']}|{r['run']}|{r['input_id']}|{r['finding']}": r['property'] for r in csv.DictReader(open(os.path.join(S.SPEC, 'llm_properties.csv')))}
A2 = {r['finding_id']: r['property'] or 'none' for r in csv.DictReader(open(os.path.join(HERE, 'annotation', 'second_annotation.csv')))}

# pairs with a valid response on both versions (pair_results.py)
VALID = {(r['scorer'], r['run'], r['case']) for r in csv.DictReader(open(os.path.join(ROOT, 'results', 'scoring', 'pair_results.csv'))) if r['strict'] in ('D', 'B', 'S', 'N')}

def lab(fid, prop):
    f = F[fid]; cid, kind = S.split_input(f['input_id'])
    if prop.startswith('author-label:'): return prop.split(':', 1)[1]
    if prop in ('none', 'not-at-relevant-location', ''): return 'N'
    return S.label(S.CASES[cid], kind, prop, VOC.get(prop, set()), f['function'], f['line'], f['input_id'])[0]

both = [fid for fid in F if fid in A1 and fid in A2]
same = sum(1 for fid in both if A1[fid] == A2[fid])
def distinguished(model, run, A):
    L = collections.defaultdict(set)
    for fid in both:
        f = F[fid]
        if (f['model'], f['run']) == (model, run): L[f['input_id']].add(lab(fid, A[fid]))
    return sum(1 for cid, c in S.CASES.items() if c['population'] == 'yes' and (model, run, cid) in VALID and 'E' in L[f'{cid}_vul'] and 'E' not in L[f'{cid}_safe'])
models = sorted({F[f]['model'] for f in both}, key=lambda m: ['openai', 'qwen', 'ollama_n', 'ollama_g', 'hkt'].index(next(p for p in ['openai', 'qwen', 'ollama_n', 'ollama_g', 'hkt'] if m.startswith(p))))
L = ['# Final annotation vs blind second annotation', '',
     f'Findings at a relevant location annotated by both: {len(both)}; same property: {same} ({100 * same / len(both):.1f}%).', '',
     'Distinguished pairs (Exact), final / second annotation:', '', '| Model | Repetition 1 | Repetition 2 | Repetition 3 |', '|---|---|---|---|']
for m in models:
    L.append(f'| {m} | ' + ' | '.join(f'{distinguished(m, r, A1)} / {distinguished(m, r, A2)}' if any(F[f]["model"] == m and F[f]["run"] == r for f in both) else '–' for r in ('1', '2', '3')) + ' |')
open(os.path.join(ROOT, 'results', 'annotation_agreement.md'), 'w').write('\n'.join(L) + '\n')
mean = lambda m, A: sum(distinguished(m, r, A) for r in ('1', '2', '3')) / 3
drops = [mean(m, A1) - mean(m, A2) for m in models]
detectors = len({r['case'] for r in csv.DictReader(open(os.path.join(ROOT, 'results', 'scoring', 'pair_results.csv')))
                 if r['population'] == 'yes' and r['strict'] == 'D' and r['run'] == '1' and r['scorer'] in
                 ('slither', 'mythril', 'aderyn', 'wake', 'semgrep', 'achecker', 'solhint', 'smartcheck', 'somo')})
text = {'findings annotated by both': f'{len(both):,}', 'same property (%)': f'{100 * same / len(both):.1f}',
        'fewer pairs with the second annotation': f'{min(drops):.0f} to {max(drops):.0f}',
        'models above the detectors, second annotation': str(sum(mean(m, A2) > detectors for m in models))}
json.dump({'tables': {}, 'text': text}, open(os.path.join(ROOT, 'results', 'paper_agreement.json'), 'w'), indent=1)
print('\n'.join(L))
