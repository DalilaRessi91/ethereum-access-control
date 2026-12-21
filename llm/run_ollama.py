"""Query a local model served by Ollama (on the Windows PC) with each benchmark input,
k independent runs per input. Same prompt, same inputs and same output layout as run_groq.py:
results/raw/llm/ollama_<model>/<input_id>__r<run>.json, skipped if present, run-major order.

Differences from Groq, recorded in every output file:
- native /api/chat endpoint, so that the context length can be set (Ollama's default on a
  12 GB GPU is 4096 tokens and would silently truncate long inputs);
- format="json" instead of response_format json_object;
- temperature 1.0 set explicitly, the default of the Groq API, so that all models are
  sampled at the same temperature;
- thinking is left at the model's default, as on Groq (no think parameter is sent);
- one request at a time; if the PC is unreachable, retry the same request every 5 minutes, at most
  12 times; HTTP errors are recorded and not retried; invalid JSON is retried up to --attempts times.

Usage:
  python3 run_ollama.py --model gemma4:31b --k 3
  python3 run_ollama.py --model gemma4:31b --k 1 --only B12_05_vul B12_05_safe
"""
import argparse, csv, json, os, time, urllib.error, urllib.request

from run_groq import SYSTEM, INSTRUCTIONS, numbered

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)


def call(host, model, src, num_ctx, max_tokens, temperature):
    body = {
        'model': model,
        'messages': [{'role': 'system', 'content': SYSTEM},
                     {'role': 'user', 'content': INSTRUCTIONS + '\n\n```solidity\n' + numbered(src) + '\n```'}],
        'format': 'json',
        'stream': False,
        'options': {'num_ctx': num_ctx, 'num_predict': max_tokens, 'temperature': temperature},
    }
    req = urllib.request.Request(host.rstrip('/') + '/api/chat', data=json.dumps(body).encode(), method='POST',
                                 headers={'Content-Type': 'application/json'})
    try:
        with urllib.request.urlopen(req, timeout=1800) as r:
            return r.status, json.loads(r.read()), body
    except urllib.error.HTTPError as e:
        return e.code, {'raw': e.read().decode(errors='replace')}, body
    except Exception as e:  # connection refused, timeout: the PC may be off
        return None, {'raw': repr(e)}, body


def parse_findings(resp):
    try:
        return json.loads(resp['message']['content']).get('findings'), None
    except Exception as exc:  # keep the raw response; parsing is re-done in analysis
        return None, repr(exc)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--host', default=os.environ.get('OLLAMA_HOST', 'http://localhost:11434'))
    ap.add_argument('--model', required=True)
    ap.add_argument('--k', type=int, default=3)
    ap.add_argument('--only', nargs='*')
    ap.add_argument('--num-ctx', type=int, default=16384)
    ap.add_argument('--max-tokens', type=int, default=6000)
    ap.add_argument('--temperature', type=float, default=1.0)
    ap.add_argument('--attempts', type=int, default=10, help='attempts per input, invalid JSON included')
    a = ap.parse_args()

    index = list(csv.DictReader(open(os.path.join(HERE, 'inputs', 'index.csv'))))
    ids = [r['input_id'] for r in index if not a.only or r['input_id'] in a.only]
    outdir = os.path.join(ROOT, 'results', 'raw', 'llm', 'ollama_' + a.model.replace(':', '_').replace('/', '_'))
    os.makedirs(outdir, exist_ok=True)

    for run in range(1, a.k + 1):
        for iid in ids:
            path = os.path.join(outdir, f'{iid}__r{run}.json')
            if os.path.exists(path):
                continue
            src = open(os.path.join(HERE, 'inputs', iid + '.sol')).read()
            bad_json = down = 0
            while True:
                t0 = time.time()
                status, resp, body = call(a.host, a.model, src, a.num_ctx, a.max_tokens, a.temperature)
                findings, perr = parse_findings(resp) if status == 200 else (None, None)
                if status == 200 and findings is None and bad_json < a.attempts - 1:
                    bad_json += 1  # invalid JSON: retried; excluded only if never valid after a.attempts
                    json.dump(dict(input_id=iid, run=run, attempt=bad_json, status='invalid JSON', response=resp,
                                   time=time.strftime('%Y-%m-%dT%H:%M:%S')),
                              open(path.replace('.json', f'.invalid{bad_json}.json'), 'w'), indent=1)
                    print(f'invalid JSON r{run} {iid} (attempt {bad_json}), retrying', flush=True)
                    continue
                if status == 200:
                    if resp.get('prompt_eval_count', 0) >= a.num_ctx:
                        perr = (perr or '') + ' prompt may be truncated'
                    rec = dict(input_id=iid, run=run, model=a.model, host='ollama', time=time.strftime('%Y-%m-%dT%H:%M:%S'),
                               request={k: v for k, v in body.items() if k != 'messages'},
                               prompt=body['messages'], response=resp, findings=findings, parse_error=perr,
                               seconds=round(time.time() - t0, 1), invalid_json_attempts=bad_json)
                    json.dump(rec, open(path, 'w'), indent=1)
                    print(f'ok r{run} {iid}: {len(findings) if findings is not None else "PARSE-ERR"} findings, '
                          f'tokens in/out {resp.get("prompt_eval_count")}/{resp.get("eval_count")}, {rec["seconds"]} s', flush=True)
                    break
                if status is None and down < 12:  # PC unreachable (restart, update): wait 5 minutes and retry
                    down += 1
                    print(f'PC unreachable on r{run} {iid} ({str(resp)[:80]}); retry {down}/12 in 5 min', flush=True)
                    time.sleep(300)
                    continue
                json.dump(dict(input_id=iid, run=run, status=status, error=resp, time=time.strftime('%Y-%m-%dT%H:%M:%S')),
                          open(path.replace('.json', '.error.json'), 'w'), indent=1)
                print(f'failed r{run} {iid}: {status} {str(resp)[:150]}', flush=True)  # HTTP error: not retried
                break


if __name__ == '__main__':
    main()
