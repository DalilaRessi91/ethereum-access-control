import csv, os, sys
os.chdir(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, '.')
from filter import DROP_ONLY_IF
from alone import A
K = list(csv.DictReader(open('table9_filtered.csv')))
def esc(x): return x.replace('|', '\\|')
L = ["""# Table 9, filtered (internal)

Kept: rules whose flagged condition can, on its own, make a contract exploitable. "yes": the
flagged condition is the vulnerability. "only if": exploitable when ordinary context holds
(the contract holds funds, users approved it, the ignored value is the authorization decision...),
so the flagged code is still the only defect. Dropped: rules whose flagged condition is never an
access-control exploit on its own, rules that need a second defect or protocol logic outside the
flagged code, and rules not exploitable on the EVM version the benchmark labels hold for (Prague).
""", f"Kept: {len(K)} rules ({sum(1 for k in K if k['exploitable_alone']=='yes')} yes, {sum(1 for k in K if k['exploitable_alone']=='only if')} only if).\n",
"| Tool | Rule | Exploitable alone | Condition | Leaf | Cases in trigger | New pair |\n|---|---|---|---|---|---|---|"]
for r in K:
    L.append("| " + " | ".join(esc(r[c]) for c in ['tool', 'rule', 'exploitable_alone', 'condition_or_reason', 'leaf', 'benchmark_cases_in_trigger', 'new_pair']) + " |")
L.append("\n## Dropped\n")
for k, why in DROP_ONLY_IF.items():
    L.append(f"- {k[0]} `{k[1]}`: {why}")
L.append("- " + "; ".join(f"{t} `{r}`" for (t, r), (a, _) in A.items() if a == 'no') + ": never an access-control exploit on their own (see the extended table).")
L.append("""
## Double check against the benchmark

- Every kept rule now has at least one benchmark case in its trigger, except Slither
  `protected-vars`, which needs source annotations (the benchmark is deliberately unannotated).
  Twenty pairs were added for the rules that had none (column "New pair"); all pass the
  exploit and honest-user tests on Prague.
- No existing case has to be excluded. Kept "yes" rules that fire on safe versions do so for a
  reason the tests rule out: guards delegated to an external contract that static rules do not
  follow (B12_14, B12_15, B11_35, B12_33), whitelists the destination rules do not model
  (B62_01-03), initializers protected by a flag rather than a caller check (AChecker on B.4.x),
  and Mythril's attacker model in which the creator may transact first (SWC-105).
- Slither `unprotected-upgrade` was dropped: on Prague a selfdestruct reached through a logic
  contract does not remove its code (EIP-6780), so the Parity-library manifestation is not
  exploitable; B.4.1 keeps its existing cases.
""")
open('TABLE9_FILTERED.md', 'w').write('\n'.join(L) + '\n')
print('ok')
