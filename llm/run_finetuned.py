"""Query the fine-tuned smart-contract models through a local llama.cpp server, with their authors' prompt formats.

Two families:
  detector  EVuLLM (Mandana et al., Electronics 2025), adapters `TrustLLM_*` (trained on the iAudit
            data) and `EVuLLM_*`. Input: the code of the defect functions of the case (the function,
            the internal functions and modifiers it uses, as listed in evaluation/spec/case_spec.csv),
            wrapped in each of the five classification prompts of the Detector of iAudit (Ma et al.,
            ICSE 2025), which EVuLLM reuses. Output: "The label is safe|vulnerable"; the label of the
            input is the majority over the five prompts. No findings: pairs are scored directly
            (vulnerable labelled vulnerable and safe labelled safe = distinguished).
  auditor   HKT-SmartAudit (arXiv 2410.13918), adapter `HKT-vul-*`. Input: the whole contract with the
            authors' instruction "List all the vulnerabilities in the following Solidity code of a
            smart contract". Output: a numbered list of vulnerabilities, annotated afterwards with the
            property vocabulary like the other LLMs.

Generation settings follow the authors where they state them: iAudit's Detector samples with
temperature 0.6, top_p 0.9, repetition penalty 1.1, at most 512 new tokens; HKT generates at most
4000 new tokens (model card); DeepSeek-R1 distillations are used at temperature 0.6.
Prompts are sent raw (no chat template), as in training.

Serving (llama.cpp, Metal): llama-server -m <base.gguf> --lora <adapter.gguf> -c 8192 --port 8081 -ngl 99
  bases: codegemma 7b (pretrained) Q4_K_M; DeepSeek-R1-Distill-Llama-8B Q4_K_M (unsloth GGUF).
  adapters: convert_lora_to_gguf.py on the Hugging Face adapters (emandana/TrustLLM_codegemma_7b_4b,
  weifar/HKT-vul-DeepSeek-R1-8b-it-v0.2).
  EVuLLM d200: its adapter (EVuLLM_codegemma_7b_4b_d200) also replaces the embeddings, so it is merged into the
  full-precision CodeGemma 7B with llm/merge_lora.py BASE_DIR ADAPTER_DIR OUT_DIR, converted with
  convert_hf_to_gguf.py --outtype f16 and quantized with llama-quantize to Q4_K_M; it is served without --lora.
Usage: python3 llm/run_finetuned.py --model evullm-trustllm --family detector --k 3
       python3 llm/run_finetuned.py --model hkt-vul-deepseek-r1-8b --family auditor --k 1
Output: results/raw/llm/finetuned_<model>/<input_id>__r<run>.json, skipped if present.
"""
import argparse, csv, json, os, re, time, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

DETECTOR_PROMPTS = [
    ("Devise a label name suitable for categorizing items as either vulnerable or safe.",
     "Please review the code. Please find out if it is vulnerable."),
    ("Suggest a label designation that clearly identifies an item's status as either vulnerable or safe.",
     "Inspect the following Solidity code. Determine if there are any vulnerabilities present."),
    ("Invent a naming label that aptly segregates items into vulnerable or safe classifications.",
     "Examine this Solidity script. Identify any potential security risks."),
    ("Formulate a label descriptor that bifurcates objects into categories of vulnerable and safe.",
     "Please assess the provided Solidity code for any security vulnerabilities."),
    ("Propose a label nomenclature that aptly differentiates between vulnerable and safe states.",
     "Evaluate the given Solidity function. Are there any security flaws?"),
]


def detector_prompt(i, code):
    desc, instr = DETECTOR_PROMPTS[i]
    return (f"Below is an instruction that describes a classification task.\n{desc}\n### Instruction:\n{instr}\n"
            f"### Input:\n```Solidity\n{code}\n```\n### Response:")


def auditor_prompt(code):
    return ("### Instruction:\nList all the vulnerabilities in the following Solidity code of a smart contract:\n\n"
            f"### Input:\n```solidity\n{code}\n```\n\n### Response:\n")


def extract(src, names):
    """Source of the functions, modifiers and constructors named in `names` (all overloads),
    in source order, plus the modifiers their headers apply."""
    spans = []
    def grab(kind, name):
        for m in re.finditer(rf"\b{kind}\s+{re.escape(name)}\s*\(", src):
            i = src.find('{', m.end())
            semi = src.find(';', m.end())
            if i < 0 or (0 <= semi < i):
                continue  # declaration without a body
            depth, j = 0, i
            while j < len(src):
                depth += {'{': 1, '}': -1}.get(src[j], 0)
                if depth == 0:
                    break
                j += 1
            start = src.rfind('\n', 0, m.start()) + 1
            spans.append((start, j + 1))
    for n in names:
        if n in ('fallback', 'receive', 'constructor'):
            for m in re.finditer(rf"\b{n}\s*\(", src):
                grab_start = m.start()
                i = src.find('{', m.end()); depth, j = 0, i
                while 0 <= i and j < len(src):
                    depth += {'{': 1, '}': -1}.get(src[j], 0)
                    if depth == 0:
                        break
                    j += 1
                spans.append((src.rfind('\n', 0, grab_start) + 1, j + 1))
        else:
            grab('function', n); grab('modifier', n)
    # modifiers applied in the extracted headers
    mods = set()
    for s, e in list(spans):
        header = src[s:src.find('{', s)]
        for m in re.finditer(r"\b([A-Za-z_]\w*)\s*(?:\([^)]*\))?", header.split(')', 1)[-1]):
            mods.add(m.group(1))
    for name in mods - set(names):
        if re.search(rf"\bmodifier\s+{re.escape(name)}\b", src):
            grab('modifier', name)
    spans = sorted(set(spans))
    merged = []
    for s, e in spans:
        if merged and s < merged[-1][1]:
            continue
        merged.append((s, e))
    return '\n\n'.join(src[s:e].strip('\n') for s, e in merged)


def generate(host, model, prompt, options):
    """llama.cpp server (`llama-server -m <base.gguf> --lora <adapter.gguf>`): the adapters are LoRA
    and current Ollama no longer applies LoRA adapters. Returns the fields used below."""
    body = json.dumps({'prompt': prompt, 'temperature': options['temperature'], 'top_p': options.get('top_p', 1.0),
                       'repeat_penalty': options.get('repeat_penalty', 1.0), 'n_predict': options['num_predict'],
                       'cache_prompt': False}).encode()
    req = urllib.request.Request(f'{host}/completion', data=body, headers={'Content-Type': 'application/json'})
    t = time.time()
    with urllib.request.urlopen(req, timeout=3600) as r:
        d = json.load(r)
    return dict(response=d.get('content', ''), eval_count=d.get('tokens_predicted'),
                done_reason='length' if d.get('stopped_limit') else 'stop', seconds=round(time.time() - t, 1))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--model', required=True)
    ap.add_argument('--family', choices=['detector', 'auditor'], required=True)
    ap.add_argument('--k', type=int, default=1)
    ap.add_argument('--only', nargs='*')
    ap.add_argument('--host', default='http://localhost:8081')
    a = ap.parse_args()
    spec = {r['case_id']: r for r in csv.DictReader(open(os.path.join(ROOT, 'evaluation', 'spec', 'case_spec.csv')))}
    index = list(csv.DictReader(open(os.path.join(HERE, 'inputs', 'index.csv'))))
    ids = [r['input_id'] for r in index if not a.only or r['input_id'] in a.only]
    outdir = os.path.join(ROOT, 'results', 'raw', 'llm', 'finetuned_' + a.model)
    os.makedirs(outdir, exist_ok=True)
    if a.family == 'detector':
        options = dict(temperature=0.6, top_p=0.9, repeat_penalty=1.1, num_predict=512, num_ctx=8192)
    else:
        options = dict(temperature=0.6, num_predict=4000, num_ctx=16384)
    for run in range(1, a.k + 1):
        for iid in ids:
            path = os.path.join(outdir, f'{iid}__r{run}.json')
            if os.path.exists(path):
                continue
            src = open(os.path.join(HERE, 'inputs', iid + '.sol')).read()
            case = iid.rsplit('_', 1)[0]
            rec = dict(input_id=iid, run=run, model=a.model, family=a.family, options=options,
                       time=time.strftime('%Y-%m-%dT%H:%M:%S'))
            if a.family == 'detector':
                if case not in spec:
                    continue  # workshop examples: no defect functions, not scored at function level
                names = [n for n in spec[case]['defect_functions'].split(';') if n]
                code = extract(src, names)
                if not code:  # the corrected version moved the routine into the constructor (B41_03)
                    code = extract(src, ['constructor'])
                if not code:
                    print(f'no function code for {iid} ({names}); skipped'); continue
                votes, outs = [], []
                for i in range(len(DETECTOR_PROMPTS)):
                    d = generate(a.host, a.model, detector_prompt(i, code), options)
                    m = re.search(r'(?i)the label is (safe|vulnerable)\b(?!\s*/)', d.get('response', ''))  # 'vulnerable/safe' is no answer
                    votes.append(m.group(1).lower() if m else None)
                    outs.append(dict(response=d.get('response'), seconds=d['seconds'], eval_count=d.get('eval_count')))
                valid = [v for v in votes if v]
                label = None
                if valid:
                    n_v = valid.count('vulnerable')
                    label = 'vulnerable' if n_v > len(DETECTOR_PROMPTS) / 2 else 'safe' if len(valid) - n_v > len(DETECTOR_PROMPTS) / 2 else None
                rec.update(code=code, votes=votes, label=label, responses=outs)
                print(f'ok r{run} {iid}: {votes} -> {label}')
            else:
                d = generate(a.host, a.model, auditor_prompt(src), options)
                rec.update(response=d.get('response'), seconds=d['seconds'], eval_count=d.get('eval_count'),
                           done_reason=d.get('done_reason'))
                print(f'ok r{run} {iid}: {d.get("eval_count")} tokens, {d["seconds"]} s')
            json.dump(rec, open(path, 'w'), indent=1)


if __name__ == '__main__':
    main()
