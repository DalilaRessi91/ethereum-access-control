"""Verify that every source listed in manifest.csv exists and matches its SHA-256."""
import csv, hashlib, os, sys
os.chdir(os.path.dirname(os.path.abspath(__file__)))
bad = 0
for r in csv.DictReader(open('manifest.csv')):
    for f, h in (('vul_file', 'vul_sha256'), ('safe_file', 'safe_sha256'), ('shared_file', 'shared_sha256')):
        if not r[f]:
            continue  # no shared file
        if hashlib.sha256(open(r[f], 'rb').read()).hexdigest() != r[h]:
            print('MISMATCH', r['case_id'], r[f]); bad += 1
print('manifest OK' if not bad else f'{bad} mismatches'); sys.exit(1 if bad else 0)
