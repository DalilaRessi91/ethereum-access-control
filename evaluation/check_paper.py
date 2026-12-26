"""Compare the regenerated tables and numbers (results/paper_*.json) with the values
printed in the paper (evaluation/paper_values.json, read from its source). Exit status 1 on any difference."""
import json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load = lambda *p: json.load(open(os.path.join(ROOT, *p)))
paper = load('evaluation', 'paper_values.json'); bad = []; n = 0
for part, expected in paper.items():
    got = load('results', f'paper_{part}.json')
    for label, rows in expected['tables'].items():
        new = got['tables'][label]
        if sorted(r[0] for r in rows) != sorted(r[0] for r in new): bad.append(f'{label}: different rows')
        # rows are matched by content: the order is a matter of presentation
        missing = [r for r in rows if r not in new]; n += sum(map(len, rows))
        bad += [f'{label}: paper {r}, regenerated {next((x for x in new if x[0] == r[0]), None)}' for r in missing]
    for name, value in expected['text'].items():
        n += 1
        if got['text'].get(name) != value: bad.append(f'{name}: paper {value!r}, regenerated {got["text"].get(name)!r}')
print('\n'.join(bad) if bad else f'{n} values of the paper checked: all match')
sys.exit(1 if bad else 0)
