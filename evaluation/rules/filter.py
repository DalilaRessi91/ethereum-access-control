"""Filtered Table 9: keep a rule only if the condition it flags can, on its own, make a contract
exploitable. 'yes' rules are kept. 'only if' rules are kept when the extra condition is ordinary
context (the contract holds funds, users approved it, the ignored value is the authorization
decision...) so that the flagged code is still the only defect; they are dropped when the extra
condition is a second defect or protocol logic outside the flagged code."""
import csv, os, sys
os.chdir(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, '.')
from alone import A
DROP_ONLY_IF = {
 ("aderyn","ecrecover"): "the defect is choosing the signature bytes as replay key; ecrecover itself is not the defect (the B5_05 fix keeps it)",
 ("semgrep","openzeppelin-ecdsa-recover-malleable"): "same as Aderyn ecrecover",
 ("semgrep","thirdweb-vulnerability"): "flags two imports; the defect is in the library versions, not in the flagged code",
 ("ccc","No whitelisting of calls proxied to another contract"): "exploitable only with a second defect in the forwarded-to code (compositional case)",
 ("slither","unprotected-upgrade"): "not exploitable at Prague: since EIP-6780 a selfdestruct reached through the logic contract no longer removes its code, so the proxies keep working (our labels hold at Prague)",
 ("slither","gelato-unprotected-randomness"): "harm depends on game logic beyond the flagged call (re-rolling a draw)",
}
NEW = {
 ("slither","arbitrary-send-erc20-permit"): "B11_39", ("slither","unused-return"): "B12_40", ("slither","costly-loop"): "B7_05",
 ("aderyn","abi-encode-packed-hash-collision"): "B5_07", ("semgrep","encode-packed-collision"): "B5_07",
 ("semgrep","bad-transferfrom-access-control"): "B11_40", ("semgrep","erc721-arbitrary-transferfrom"): "B11_41",
 ("semgrep","accessible-selfdestruct"): "B11_42", ("semgrep","uniswap-callback-not-protected"): "B11_43",
 ("semgrep","uniswap-v4-callback-not-protected"): "B11_44", ("semgrep","oracle-price-update-not-restricted"): "B11_45",
 ("semgrep","sense-missing-oracle-access-control"): "B11_46", ("semgrep","compound-sweeptoken-not-restricted"): "B11_47",
 ("semgrep","rigoblock-missing-access-control"): "B11_48", ("smartcheck","SOLIDITY_UNCHECKED_CALL"): "B12_41",
 ("semgrep","redacted-cartel-custom-approval-bug"): "B12_42", ("semgrep","tecra-coin-burnfrom-bug"): "B12_43",
 ("semgrep","superfluid-ctx-injection"): "B12_44", ("semgrep","erc20-public-transfer"): "B32_06",
 ("semgrep","public-transfer-fees-supporting-tax-tokens"): "B32_07", ("semgrep","proxy-storage-collision"): "B42_05",
}
T = list(csv.DictReader(open('table9_extended.csv')))
keep = []
for r in T:
    a = A.get((r['tool'], r['rule']))
    if not a: continue
    ans, why = a
    if ans == 'no': continue
    if (r['tool'], r['rule']) in DROP_ONLY_IF: continue
    r = dict(r); r['exploitable_alone'] = ans; r['condition_or_reason'] = why
    r['new_pair'] = NEW.get((r['tool'], r['rule']), '')
    keep.append(r)
cols = ['tool','rule','provenance','implemented_property','exploitable_alone','condition_or_reason','leaf','benchmark_cases_in_trigger','new_pair','observed_on_pairs','note']
with open('table9_filtered.csv','w',newline='') as fh:
    w = csv.DictWriter(fh, fieldnames=cols, extrasaction='ignore'); w.writeheader(); w.writerows(keep)
dropped = [(r['tool'], r['rule'], (A.get((r['tool'], r['rule'])) or ('n/a',''))[0]) for r in T if r not in keep and not any(k['tool']==r['tool'] and k['rule']==r['rule'] for k in keep)]
print(len(keep), 'kept;', sum(1 for k in keep if k['exploitable_alone']=='yes'), 'yes,', sum(1 for k in keep if k['exploitable_alone']=='only if'), 'only if')
print('dropped only-if:', list(DROP_ONLY_IF))
