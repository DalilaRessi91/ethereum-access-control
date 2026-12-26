"""List every LLM finding that lies at a relevant location of its case (location rule of evaluation/score.py),
for every repetition, with its full text. HKT-SmartAudit answers in prose: its numbered items are split into
findings and the function each refers to is inferred from the backticked names in the item.
Output: results/derived/llm_findings.csv (finding_id = model|run|input_id|n). Used by pair_results.py for HKT
and by annotation_agreement.py."""
import sys, os, re, csv
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.argv = ['x']; sys.path.insert(0, HERE)
import score as S
import responses
HKT = 'hkt-vul-deepseek-r1-8b'
JSON_MODELS = ['openai_gpt-oss-120b', 'qwen_qwen3.8-27b', 'ollama_nemotron-3-nano_30b', 'ollama_glm-4.7-flash_q4_K_M']

def at_location(iid, function, line):
    cid, kind = S.split_input(iid); c = S.CASES[cid]
    if kind == 'proxy' or function in c['functions']: return True
    if not function and line and c['variables']:
        src = S.source_line(iid, line)
        return any(re.search(r'\b' + re.escape(v) + r'\b', src) for v in c['variables'])
    return False

def hkt_items(text):
    text = re.sub(r'```.*?```', '', text or '', flags=re.S)
    for it in re.split(r'\n\s*(?=\d+\.\s+\*\*)', text):
        m = re.match(r'\s*(\d+)\.\s+\*\*(.+?)\*\*(.*)', it, flags=re.S)
        if m: yield m.group(2).strip(), re.sub(r'\s+', ' ', m.group(3)).replace('**', '').strip()

rows = []
for m in JSON_MODELS:
    for run in (1, 2, 3):
        seen = set()
        for iid, record in responses.read(m, run):
            cid, kind = S.split_input(iid)
            if iid in seen or cid not in S.CASES: continue
            fs = record.get('findings')
            if fs is None: continue
            seen.add(iid)
            for i, x in enumerate(fs, 1):
                fn = str(x.get('function') or '').split('(')[0].split('.')[-1].strip(); line = str(x.get('line') or '')
                if at_location(iid, fn, line):
                    rows.append(dict(finding_id=f'{m}|{run}|{iid}|{i}', model=m, run=run, input_id=iid, version=kind, function=fn,
                                     line=line, title=str(x.get('title', '')), description=str(x.get('description', ''))))
for run in (1, 2, 3):
    for iid, d in responses.read(f'finetuned_{HKT}', run):
        cid, kind = S.split_input(iid)
        if cid not in S.CASES: continue
        c = S.CASES[cid]
        for n, (title, body) in enumerate(hkt_items(d.get('response')), 1):
            desc = re.split(r'Impact:|Mitigation:', re.sub(r'^.*?Description:\s*', '', body))[0].strip()
            idents = re.findall(r'`([A-Za-z_][A-Za-z0-9_]*)\(?\)?`', title + ' ' + desc)
            fn = next((x for x in idents if x in c['functions']), '')
            if kind == 'proxy' or fn or any(x in c['variables'] for x in idents):
                rows.append(dict(finding_id=f'{HKT}|{run}|{iid}|{n}', model=HKT, run=run, input_id=iid,
                                 version=kind, function=fn or (idents[0] if idents else ''), line='', title=title, description=desc))
out = os.path.join(ROOT, 'results', 'derived', 'llm_findings.csv')
with open(out, 'w', newline='') as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator='\n'); w.writeheader(); w.writerows(rows)
print(len(rows), 'findings at a relevant location ->', os.path.relpath(out, ROOT))
