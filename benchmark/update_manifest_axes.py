"""Rewrite the manifest rows of the generated controlled subsets from axes_manifest.csv and the files
on disk (hashes, diff size, function names). Run after generate_axes.py."""
import csv, difflib, hashlib
M = list(csv.DictReader(open('manifest.csv'))); F = list(M[0].keys())
A = {r['case_id']: r for r in csv.DictReader(open('axes_manifest.csv'))}
for r in M:
    a = A.get(r['case_id'])
    if not a:
        continue
    d = 'src/pairs/' + ('B1_1' if a['leaf'] == 'B.1.1' else 'B1_2') + '/' + a['case_id']
    v, s = d + '_vul.sol', d + '_safe.sol'
    x, y = open(s).read().splitlines(), open(v).read().splitlines()
    r.update(operation=a['operation'], safe_guard_form=a['safe_guard_form'], vulnerable_function=a['vulnerable_function'],
             description=a['description'], vul_file=v, safe_file=s, axis_level=a['axis_level'],
             vul_sha256=hashlib.sha256(open(v, 'rb').read()).hexdigest(), safe_sha256=hashlib.sha256(open(s, 'rb').read()).hexdigest(),
             diff_lines=str(sum(1 for l in difflib.unified_diff(x, y, lineterm='', n=0) if l[:1] in '+-' and not l.startswith(('+++', '---')))))
    r['controlled_axis'] = {'B11_20': 'operation;mechanism', 'B12_19': 'operation;mechanism;error'}.get(r['case_id'], a['controlled_axis'])
with open('manifest.csv', 'w', newline='') as fh:
    w = csv.DictWriter(fh, fieldnames=F); w.writeheader(); w.writerows(M)
print('updated', sum(1 for r in M if r['case_id'] in A), 'rows')
