"""Build catalog_raw.csv (tool, rule, title, doc, severity) from the extracted catalogues
(run extract_catalogs.sh first). AChecker, SoMo, Mando and CCC have no catalogue; their rules are
taken from their outputs and listed directly in rows.py."""
import csv, glob, json, os, re, xml.etree.ElementTree as ET
H = os.path.dirname(os.path.abspath(__file__)); C = os.path.join(H, 'catalogs')
rows = []
for d in json.load(open(f'{C}/slither.json')):
    rows.append(('slither', d['check'], d['title'], d.get('description', '')[:300], d['impact']))
for l in open(f'{C}/mythril.txt'):
    if ':' in l:
        a, b = l.split(':', 1); rows.append(('mythril', a.strip(), b.strip(), '', ''))
sev = ''
for l in open(f'{C}/aderyn_registry.txt'):
    m = re.match(r'^(\S+)\s+- (.*)', l.rstrip())
    if m: rows.append(('aderyn', m.group(1), m.group(2), '', sev))
    elif l.strip() in ('Low', 'High', 'Medium'): sev = l.strip()
for f in glob.glob(f'{C}/semgrep-rules/**/*.y*ml', recursive=True):
    t = open(f).read()
    for m in re.finditer(r'-\s*id:\s*(\S+)[\s\S]*?message:\s*(?:>-?\s*\n)?\s*(.+)', t):
        rows.append(('semgrep', m.group(1), m.group(2).strip()[:200], os.path.relpath(f, C), ''))
for f in glob.glob(f'{C}/solhint/rules/*/*.js'):
    if f.endswith('index.js'): continue
    t = open(f).read(); rid = re.search(r"ruleId\s*=\s*'([^']+)'", t); desc = re.search(r"description:\s*['`\"](.+?)['`\"],", t)
    if rid: rows.append(('solhint', rid.group(1), desc.group(1)[:200] if desc else '', f.split('/')[-2], ''))
for f in glob.glob(f'{C}/wake/*.py'):
    t = open(f).read(); n = re.search(r'@detector\.command\(name="([^"]+)"', t) or re.search(r'name="([^"]+)"', t)
    doc = re.search(r'"""([\s\S]+?)"""', t)
    if n and not f.endswith(('utils.py', '__init__.py')):
        rows.append(('wake', n.group(1), doc.group(1).strip().split('\n')[0] if doc else '', os.path.basename(f), ''))
ns = {'c': 'http://www.smartdec.ru/SmartCheck/Conditions'}
for rule in ET.parse(f'{C}/smartcheck-solidity-rules.xml').getroot().findall('c:Rule', ns):
    pats = rule.findall('.//c:Pattern', ns)
    sev = {p.findtext('c:Severity', namespaces=ns) for p in pats}
    rows.append(('smartcheck', rule.findtext('c:RuleId', namespaces=ns), f'{len(pats)} XPath patterns', '', ';'.join(sorted(s for s in sev if s))))
with open(os.path.join(H, 'catalog_raw.csv'), 'w', newline='') as fh:
    w = csv.writer(fh); w.writerow(['tool', 'rule', 'title', 'doc', 'severity']); w.writerows(rows)
print(len(rows), 'rules')
