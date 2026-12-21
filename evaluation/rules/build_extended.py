"""Build the extended Table 9 (internal): table9_extended.csv and TABLE9_EXTENDED.md."""
import csv, json, collections, os, sys
H = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(H))
os.chdir(H); sys.path.insert(0, H)
from rows import R
from alone import A
# where each rule fired on case code: vulnerable / safe versions of the benchmark pairs
FIRED = collections.defaultdict(lambda: collections.defaultdict(set))
for f in csv.DictReader(open(os.path.join(ROOT, 'results', 'derived', 'findings.csv'))):
    if f['in_case_code'] not in ('True', ''):
        continue
    iid = f['input_id']; key = f"{f['tool']}||{f['rule']}"
    kind = 'vul' if iid.endswith('_vul') else 'safe' if iid.endswith('_safe') else 'other'
    FIRED[key][kind].add(iid.rsplit('_', 1)[0] if kind != 'other' else iid)
FIRED = {k: {a: sorted(b) for a, b in v.items()} for k, v in FIRED.items()}
CAT = list(csv.DictReader(open('catalog_raw.csv')))

def fired(tool, rule):
    keys = [k for k in FIRED if k.split('||')[0] == tool and
            (k.split('||')[1] == rule or (tool == 'mythril' and k.split('||')[1].startswith(rule.split(' ')[0] + ' ')
             and rule.split(' ')[0] != 'SWC-107') or (tool == 'mythril' and k.split('||')[1].lower().startswith(rule.lower())))]
    v, s = set(), set()
    for k in keys:
        v |= set(FIRED[k].get('vul', [])); s |= set(FIRED[k].get('safe', []))
    if not v and not s:
        return 'never', 0, 0, 0
    D, B, S = sorted(v - s), sorted(v & s), sorted(s - v)
    def short(x): return ','.join(x) if len(x) <= 6 else f"{len(x)} pairs"
    txt = '; '.join(f'{n}: {short(x)}' for n, x in (('D', D), ('B', B), ('S', S)) if x)
    return txt, len(D), len(B), len(S)

out = []
for tool, rule, prov, prop, cls, leaf, rep, note in R:
    obs, d, b, s_ = fired(tool, rule)
    ex, why = A.get((tool, rule), ('n/a (not access control)', ''))
    out.append(dict(tool=tool, rule=rule, provenance=prop and prov, implemented_property=prop, evidence_class=cls,
                    exploitable_alone=ex, condition_or_reason=why,
                    leaf=leaf, benchmark_cases_in_trigger=rep, observed_on_pairs=obs, note=note))
with open('table9_extended.csv', 'w', newline='') as fh:
    w = csv.DictWriter(fh, fieldnames=list(out[0])); w.writeheader(); w.writerows(out)

# excluded catalogue rules (not access control), for completeness
listed = {(r[0], r[1]) for r in R}
excl = [(c['tool'], c['rule'], c['title']) for c in CAT if (c['tool'], c['rule']) not in listed
        and not c['doc'].startswith(('semgrep-rules/rust', 'semgrep-rules/cairo'))]
with open('excluded_rules.csv', 'w', newline='') as fh:
    w = csv.writer(fh); w.writerow(['tool', 'rule', 'title']); w.writerows(excl)
print(len(out), 'rows;', len(excl), 'catalogue rules judged unrelated;',
      collections.Counter(o['evidence_class'].split(' ')[0] for o in out))
