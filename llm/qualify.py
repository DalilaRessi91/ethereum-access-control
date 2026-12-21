"""Run and score the qualification set (QUALIFICATION.md) for one local model."""
import json, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SET = {'B11_02': 'mint', 'B12_05': 'pay', 'B21_01': 'withdraw', 'B22_01': 'transfer', 'B32_01': '_mint',
       'B41_01': 'initialize', 'B44_01': 'Walet', 'B5_01': 'cash', 'B62_01': 'runModule', 'B63_01': 'swap'}
model = sys.argv[1]
subprocess.run([sys.executable, os.path.join(HERE, 'run_ollama.py'), '--model', model, '--k', '1',
                '--only'] + [c + '_vul' for c in SET], check=False)
d = os.path.join(ROOT, 'results', 'raw', 'llm', 'ollama_' + model.replace(':', '_').replace('/', '_'))
hits, secs, rows = 0, [], []
for c, fn in SET.items():
    p = os.path.join(d, f'{c}_vul__r1.json')
    if not os.path.exists(p):
        rows.append(f'{c}: no valid JSON after 10 attempts'); continue
    r = json.load(open(p)); secs.append(r['seconds'])
    ok = any(f.get('access_control') and (f.get('function') or '').split('(')[0].strip() == fn for f in r['findings'] or [])
    hits += ok; rows.append(f"{c}: {'hit' if ok else 'miss'} ({r['seconds']} s)")
print('\n'.join(rows))
fmt_ok = len(secs) == len(SET)
print(f'{model}: {hits}/10 hits, format {"ok" if fmt_ok else "FAILED"}, mean {sum(secs)/max(len(secs),1):.0f} s/request ->',
      'QUALIFIED' if hits >= 5 and fmt_ok else 'EXCLUDED')
