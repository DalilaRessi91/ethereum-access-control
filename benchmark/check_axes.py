"""Check that the controlled subsets differ only in the factor under study.
Within a pair: the vulnerable version differs from the safe one only in the guard lines.
Across the operation axis: every safe version shares the skeleton and the guard; only the
privileged function body, its state and helpers differ. Across the mechanism axis: every safe
version shares the skeleton, the function header and the operation; only the guard and the
state it reads differ. Usage: python3 check_axes.py"""
import csv, difflib, sys
R = list(csv.DictReader(open('axes_manifest.csv')))
SKEL = ['pragma solidity 0.8.19;', 'contract Vault', 'receive() external payable {}']
OP_SKEL = SKEL + ['address public owner;', 'constructor() payable {', 'owner = msg.sender;', 'require(msg.sender == owner);']
MECH_SKEL = SKEL + ['to.transfer(amount);']
GUARD_TOKENS = ('require(', 'onlyOwner', 'onlyRole', 'modifier', '_;', 'msg.sender')
bad = 0
def lines(p): return [l.strip() for l in open(p).read().splitlines() if l.strip()]
for r in R:
    d = 'src/pairs/' + ('B1_1' if r['leaf'] == 'B.1.1' else 'B1_2') + '/' + r['case_id']
    s, v = lines(d + '_safe.sol'), lines(d + '_vul.sol')
    skel = OP_SKEL if r['controlled_axis'] in ('operation', 'error') else MECH_SKEL
    for k in skel:
        if not any(k in l for l in s): print('SKELETON', r['case_id'], 'missing', k); bad += 1
    changed = [l for l in difflib.unified_diff(s, v, lineterm='', n=0) if l[:1] in '+-' and not l.startswith(('+++', '---'))]
    if not changed or not all(any(t in l for t in GUARD_TOKENS) or l[1:].strip().startswith('function withdraw') for l in changed):
        print('PAIR DIFF NOT CONFINED TO THE GUARD', r['case_id'], changed); bad += 1
# across the mechanism axis the function header and operation must be the same (on-behalf excepted)
for leaf in ('B.1.1', 'B.1.2'):
    mech = [r for r in R if r['leaf'] == leaf and r['controlled_axis'] == 'mechanism' and r['axis_level'] != 'on behalf of an account']
    hdrs = set()
    for r in mech:
        d = 'src/pairs/' + ('B1_1' if leaf == 'B.1.1' else 'B1_2') + '/' + r['case_id']
        h = [l for l in lines(d + '_safe.sol') if l.startswith('function withdraw')][0]
        hdrs.add(h.split(')')[0] + ')')
    if len(hdrs) != 1: print('MECHANISM AXIS HEADERS DIFFER', leaf, hdrs); bad += 1
print('axes OK' if not bad else f'{bad} problems'); sys.exit(1 if bad else 0)
