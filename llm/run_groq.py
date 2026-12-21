"""Query an LLM on Groq with each benchmark input, k independent runs per input.

Resumable: every (input, run) is stored as results/raw/llm/<model>/<input_id>__r<run>.json and
skipped if present. Runs are ordered run-major (all inputs for run 1, then run 2, ...)
so partial results are usable. Stops cleanly when the daily quota is exhausted.

Usage:
  python3 llm/run_groq.py --k 3                    # all inputs
  python3 llm/run_groq.py --k 1 --only B12_05_vul B12_05_safe v1_missing_revert
The API key is read from the environment variable GROQ_API_KEY and never printed.
"""
import argparse, csv, json, os, random, sys, time, urllib.error, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
URL = 'https://api.groq.com/openai/v1/chat/completions'

SYSTEM = 'You are a smart contract security auditor.'
INSTRUCTIONS = """Audit the following Solidity smart contract for security vulnerabilities.
Report every vulnerability you find. Source lines are numbered.

Return only a JSON object of this form:
{"findings": [{"function": "<function name, or null>",
               "line": <line number, or null>,
               "title": "<short title>",
               "description": "<what is wrong and how it can be exploited>",
               "access_control": <true if the vulnerability concerns access control, else false>}]}
If you find no vulnerability, return {"findings": []}."""


def numbered(src):
    lines = src.rstrip('\n').split('\n')
    width = len(str(len(lines)))
    return '\n'.join(f'{i + 1:>{width}}| {l}' for i, l in enumerate(lines))


def call(model, src, key, max_tokens):
    body = {
        'model': model,
        'messages': [{'role': 'system', 'content': SYSTEM},
                     {'role': 'user', 'content': INSTRUCTIONS + '\n\n```solidity\n' + numbered(src) + '\n```'}],
        'response_format': {'type': 'json_object'},
        'max_completion_tokens': max_tokens,
    }
    req = urllib.request.Request(URL, data=json.dumps(body).encode(), method='POST',
                                 headers={'Authorization': 'Bearer ' + key,
                                          'Content-Type': 'application/json',
                                          'User-Agent': 'ac-benchmark-eval/1.0'})
    try:
        with urllib.request.urlopen(req, timeout=300) as r:
            return r.status, dict(r.headers), json.loads(r.read()), body
    except urllib.error.HTTPError as e:
        raw = e.read()
        try:
            payload = json.loads(raw)
        except ValueError:
            payload = {'raw': raw.decode(errors='replace')}
        return e.code, dict(e.headers), payload, body


def parse_findings(resp):
    try:
        content = resp['choices'][0]['message']['content']
        return json.loads(content).get('findings'), None
    except Exception as exc:  # keep the raw response; parsing is re-done in analysis
        return None, repr(exc)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--model', default='openai/gpt-oss-120b')
    ap.add_argument('--k', type=int, default=3)
    ap.add_argument('--only', nargs='*')
    ap.add_argument('--max-tokens', type=int, default=6000)
    ap.add_argument('--min-interval', type=float, default=7.0, help='seconds between requests (10 RPM limit)')
    a = ap.parse_args()
    key = os.environ.get('GROQ_API_KEY')
    if not key:
        sys.exit('GROQ_API_KEY not set')

    index = list(csv.DictReader(open(os.path.join(HERE, 'inputs', 'index.csv'))))
    ids = [r['input_id'] for r in index]
    if a.only:
        ids = [i for i in ids if i in set(a.only)]
    random.Random(2026).shuffle(ids)  # fixed order, independent of pair adjacency
    outdir = os.path.join(ROOT, 'results', 'raw', 'llm', a.model.replace('/', '_'))
    os.makedirs(outdir, exist_ok=True)

    last = 0.0
    for run in range(1, a.k + 1):
        for iid in ids:
            path = os.path.join(outdir, f'{iid}__r{run}.json')
            if os.path.exists(path) or os.path.exists(path.replace('.json', '.repaired.json')):
                continue  # a valid response, or a rejected one recovered by repair_failed.py
            src = open(os.path.join(HERE, 'inputs', iid + '.sol')).read()
            for attempt in range(6):
                wait = a.min_interval - (time.time() - last)
                if wait > 0:
                    time.sleep(wait)
                last = time.time()
                status, headers, resp, body = call(a.model, src, key, a.max_tokens)
                rl = {k: v for k, v in headers.items() if k.lower().startswith(('x-ratelimit', 'retry-after'))}
                if status == 200:
                    findings, perr = parse_findings(resp)
                    rec = dict(input_id=iid, run=run, model=a.model, time=time.strftime('%Y-%m-%dT%H:%M:%S'),
                               request={k: v for k, v in body.items() if k != 'messages'},
                               prompt=body['messages'], response=resp, findings=findings,
                               parse_error=perr, ratelimit=rl)
                    json.dump(rec, open(path, 'w'), indent=1)
                    u = resp.get('usage', {})
                    print(f'ok r{run} {iid}: {len(findings) if findings is not None else "PARSE-ERR"} findings, '
                          f'tokens in/out {u.get("prompt_tokens")}/{u.get("completion_tokens")}, '
                          f'remaining req {rl.get("x-ratelimit-remaining-requests")}', flush=True)
                    break
                msg = json.dumps(resp)[:300]
                if status == 429:
                    ra = float(headers.get('retry-after') or headers.get('Retry-After') or 30)
                    if ra > 600:  # daily quota exhausted: stop, resume later
                        print(f'daily limit reached (retry-after {ra:.0f}s); stopping. {msg}', flush=True)
                        return
                    print(f'429, waiting {ra:.0f}s', flush=True)
                    time.sleep(ra + 1)
                    continue
                print(f'error {status} on {iid} r{run}: {msg}', flush=True)
                if status >= 500:
                    time.sleep(30)
                    continue
                json.dump(dict(input_id=iid, run=run, model=a.model, status=status, error=resp),
                          open(path.replace('.json', '.error.json'), 'w'), indent=1)
                break


if __name__ == '__main__':
    main()
