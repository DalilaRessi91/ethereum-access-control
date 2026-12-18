"""Compare every regenerated table and number with the values printed in the paper.
Expected values: expected_numbers.json (detection), expected_numbers_empirical.json (empirical section),
expected_tables.json (cells of the empirical tables). Exit status 1 on any mismatch."""
import glob, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tex_tables import parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EV = os.path.join(ROOT, 'evaluation')


def walk(e, g, path):
    if isinstance(e, dict):
        return [b for k, v in e.items() for b in walk(v, g.get(k) if isinstance(g, dict) else None, path + [k])]
    return [] if e == g else [f"{'.'.join(path)}: paper {e!r}, regenerated {g!r}"]


bad = []
for exp, got in (('expected_numbers.json', 'numbers.json'), ('expected_numbers_empirical.json', 'numbers_empirical.json')):
    bad += walk(json.load(open(os.path.join(EV, exp))), json.load(open(os.path.join(ROOT, 'results', got))), [got])
tables = {}
for f in glob.glob(os.path.join(ROOT, 'results', 'tables', '*.tex')):
    tables.update(parse(open(f).read()))
bad += walk(json.load(open(os.path.join(EV, 'expected_tables.json'))), tables, ['tables'])
print('\n'.join(bad) if bad else 'all tables and numbers match the paper')
sys.exit(1 if bad else 0)
