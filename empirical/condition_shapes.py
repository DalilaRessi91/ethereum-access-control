"""Form of the caller-dependent require/if conditions, and OpenZeppelin access contracts extended or imported
(Section 5: how the caller is referred to, form of the condition, number of joined terms, OpenZeppelin contracts).
Input: the database of ac_ast.py, and the corpus, from which the names of the OpenZeppelin contracts are read; the
number of names found in each file is checked against the count stored by the AST analysis.
Usage: python3 empirical/condition_shapes.py path/to/ac_ast_results.sqlite path/to/corpus
Output: results/empirical/condition_shapes.csv (group, name, detail, count)."""
import collections, csv, json, os, re, sqlite3, sys, zlib
from multiprocessing import Pool
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from export_aggregates import DIRECT_STUDY
OUT = os.path.join(os.path.dirname(HERE), 'results', 'empirical', 'condition_shapes.csv')
OZ = set('''Ownable Ownable2Step AccessControl IAccessControl AccessControlCrossChain AccessControlEnumerable
IAccessControlEnumerable AccessControlDefaultAdminRules IAccessControlDefaultAdminRules AccessManager
IAccessManager AccessManaged IAccessManaged IAuthority AuthorityUtils'''.split())
CALLERS = {'msg.sender': 'msg.sender', '_msgSender_name_only': '_msgSender()', 'tx.origin': 'tx.origin'}
TOKEN = re.compile(r'/\*.*?\*/|//[^\n\r]*|"(?:\\.|[^"\\\n])*"|\'(?:\\.|[^\'\\\n])*\'', re.S)
HEADER = re.compile(r'\b(?:contract|interface)\s+[\w$]+\s+is\s+([^{;]*)\{')
IMPORT = re.compile(r'\bimport\b[^;]*?["\']([^"\']+)["\']')
OZ_PATH = re.compile(r'(?:^|/)@?openzeppelin/contracts(?:-upgradeable)?/access/', re.I)


# ---- patterns: [node type, attributes..., [role, index, child]...] ----
def kids(t): return [c[2] for c in t[1:] if isinstance(c, list) and len(c) == 3 and isinstance(c[0], str)]
def attrs(t): return [a for a in t[1:] if isinstance(a, str)]
def is_caller(t):
    return t in (['msg.sender'], ['tx.origin']) or bool(t and t[0] == 'FunctionCall' and '_msgSender_name_only' in attrs(t))
def has_caller(t): return is_caller(t) or any(has_caller(k) for k in kids(t))
def callee(t):
    for c in t[1:]:
        if isinstance(c, list) and len(c) == 3 and c[0] == 'expression' and c[2] and c[2][0] in ('Identifier', 'MemberAccess'):
            if len(c[2]) > 1 and isinstance(c[2][1], str): return c[2][1]
    return None
def has_role(t): return (t[0] == 'FunctionCall' and callee(t) == 'hasRole') or any(has_role(k) for k in kids(t))
def strip(t):  # negations and parentheses around the condition
    while t and ((t[0] == 'UnaryOperation' and '!' in attrs(t)) or t[0] == 'TupleExpression') and kids(t): t = kids(t)[0]
    return t
def op(t): return attrs(t)[0] if t and t[0] == 'BinaryOperation' and attrs(t) else ''
def operators(t):
    s = strip(t)
    return {op(s)}.union(*(operators(k) for k in kids(s))) if op(s) in ('&&', '||') else set()
def terms(t):
    s = strip(t)
    if op(s) in ('&&', '||'): return [x for k in kids(s) for x in terms(k)]
    return [shape(s) if has_caller(s) or has_role(s) else 'no caller']


def shape(t):
    s = strip(t); o = op(s)
    if o in ('&&', '||'):
        return 'both operators' if len(operators(s)) > 1 else {'&&': 'conjunction', '||': 'disjunction'}[o]
    if o in ('==', '!='):
        a, b = kids(s)
        if is_caller(a) and is_caller(b): return 'sender and origin'
        if not is_caller(a) and not is_caller(b): return 'other'
        r = b if is_caller(a) else a
        if r[0] == 'Identifier': return 'variable'
        if r[0] == 'Literal' or (r[0] == 'FunctionCall' and 'typeConversion' in attrs(r)): return 'constant or converted address'
        if r[0] == 'FunctionCall': return 'owner() getter' if callee(r) == 'owner' else 'result of another call'
        return 'mapping or struct element'
    if o in ('<', '>', '<=', '>='): return 'ordering comparison'
    if s[0] == 'IndexAccess' or (s[0] == 'MemberAccess' and kids(s) and kids(s)[0][0] == 'IndexAccess'): return 'mapping lookup'
    if s[0] == 'FunctionCall': return 'role query' if callee(s) == 'hasRole' else 'call that receives the caller' if has_caller(s) else 'other'
    return 'other'


def openzeppelin(path, bases, imports, corpus, count):
    text = open(os.path.join(corpus, path), encoding='utf-8', errors='replace').read()
    text = TOKEN.sub(lambda m: m[0] if m[0][0] in '"\'' else ' ', text)
    b = [re.sub(r'\([^()]*(?:\([^()]*\)[^()]*)*\)', '', x).strip().split('.')[-1].strip()
         for h in HEADER.findall(text) for x in re.split(r',(?![^(]*\))', h)]
    b = [x for x in b if x in OZ]
    i = [x.rsplit('/', 1)[-1] for x in IMPORT.findall(text) if OZ_PATH.search(x)]
    assert (len(b), len(i)) == (bases, imports), path
    for x in set(b): count['extended', x, ''] += 1
    for x in {re.sub(r'(Upgradeable)?\.sol$', '', y) for y in i}: count['imported', x, ''] += 1
    if b: count['extended', 'any', ''] += 1
    if i: count['imported', 'any', ''] += 1


def work(job):
    db, corpus, paths = job
    con = sqlite3.connect(f'file:{db}?mode=ro', uri=True); count = collections.Counter()
    for path in paths:
        blob, = con.execute('select evidence from ast_direct_files where study=? and path=?', (DIRECT_STUDY, path)).fetchone()
        f = json.loads(zlib.decompress(blob))['features']; seen = set()
        for c in f.get('conditions', []):
            if c['kind'] not in ('require', 'IfStatement'): continue
            p = c.get('alias_normalized_pattern') or c['pattern']; forms = set(c.get('caller_forms') or []) & set(CALLERS)
            if not (forms or c.get('local_sender_aliases') or has_role(p)): continue
            kind = 'if' if c['kind'] == 'IfStatement' else 'require'; s = shape(p)
            count['conditions', s, kind] += 1; seen |= {s, 'any'}
            for x in forms: count['caller expression', CALLERS[x], ''] += 1
            count['location', 'modifier' if 'ModifierDefinition' in c['scope'] else 'function', ''] += 1
            t = terms(p)
            if len(t) > 1:
                count['joined terms', len(t), kind] += 1
                if t == ['variable', 'variable']: count['two variables', '', kind] += 1
        for s in seen: count['files', s, ''] += 1
        n = f['counts']
        if n.get('oz_base_name_only') or n.get('oz_access_import'):
            openzeppelin(path, n.get('oz_base_name_only', 0), n.get('oz_access_import', 0), corpus, count)
    return count


if __name__ == '__main__':
    db, corpus = sys.argv[1:]
    paths = [r[0] for r in sqlite3.connect(f'file:{db}?mode=ro', uri=True).execute(
        "select path from ast_direct_files where study=? and status='ok'", (DIRECT_STUDY,))]
    total = collections.Counter()
    with Pool(6) as pool:
        for c in pool.imap_unordered(work, [(db, corpus, paths[i:i + 500]) for i in range(0, len(paths), 500)]): total.update(c)
    with open(OUT, 'w', newline='') as fh:
        w = csv.writer(fh, lineterminator='\n'); w.writerow(['group', 'name', 'detail', 'count'])
        w.writerows([*k, v] for k, v in sorted(total.items(), key=lambda x: (x[0][0], -x[1], str(x[0]))))
    print(len(paths), 'files ->', os.path.relpath(OUT, os.path.dirname(HERE)))
