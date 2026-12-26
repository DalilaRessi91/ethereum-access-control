"""Build case_spec.csv: for every benchmark case, the defect locations and the properties
that count as Exact. Built only from the manifest, the sources, rule_properties.csv and llm_vocabulary.csv
(never from tool or model outputs). Partial is not listed per case: it is any property
mapped to the case's leaf that is not Exact for the case. Review this file, then freeze it."""
import csv, os, re
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
BENCH = os.path.join(ROOT, 'benchmark')
M = [r for r in csv.DictReader(open(os.path.join(BENCH, 'manifest.csv')))]

# Functions reached by the exploit besides the defect function (sinks, helpers), read from the code.
EXTRA = {'B11_01':'withdraw','B11_04':'collectFees','B11_07':'fallback','B11_12':'claim','B11_16':'_withdraw','B12_09':'fallback',
 'B12_10':'pay','B32_02':'release','B32_03':'fallback','B32_04':'withdraw','B32_05':'mint','B41_01':'sweep','B41_02':'withdraw',
 'B42_01':'emergencyWithdraw','B42_04':'withdraw','B43_01':'withdraw','B43_02':'withdraw;initialize','B43_03':'withdraw','B44_01':'withdraw',
 'B44_02':'withdraw','B44_03':'withdraw','B61_01':'withdraw','B62_01':'withdraw','B11_17':'_transferOwnership','B12_16':'_transferOwnership',
 'B11_18':'_grantRole','B12_17':'_grantRole','B11_19':'_setTreasury;collect','B12_18':'_setTreasury;collect','B11_20':'_withdraw','B12_19':'_withdraw',
 'B11_21':'_pay','B12_20':'_pay','B11_22':'_mint;redeem','B12_21':'_mint;redeem','B11_23':'_burn','B12_22':'_burn',
 'B11_24':'_setImplementation;fallback','B12_23':'_setImplementation;fallback','B11_25':'_pause','B12_24':'_pause','B11_26':'_unpause','B12_25':'_unpause',
 'B11_27':'_close','B12_26':'_close','B11_28':'_execute','B12_27':'_execute','B21_02':'onlyOwner','B12_03':'onlyOperator','B12_04':'onlyOwner',
 'B12_05':'_isAdmin','B61_02':'_msgSender;transfer','B22_01':'transfer',
 'B11_39':'withdraw','B11_41':'_transfer','B11_45':'sell','B11_46':'redeem;_updateOracle','B12_42':'_approve','B12_44':'withdraw','B42_05':'withdraw','B5_07':'withdraw'}
for c in [f'B11_{i}' for i in range(29, 38)] + [f'B12_{i}' for i in range(28, 40)]:
    EXTRA.setdefault(c, '_withdraw')
# State variables that are the defect (findings located only by a line on their declaration).
VARS = {'B31_01':'recoveryCodeHash;recoveryCode','B31_02':'codes;codeHashes','B31_03':'count','B31_04':'reserve','B42_02':'initialized',
        'B42_05':'proxyAdmin;AdminProxy'}  # B42_05: the defect is the proxy's state variable, reported at the proxy declaration

def ether(src):
    return bool(re.search(r'call\{value|\.send\(|(?<!token)(?<!Token)(?<!tokenIn)\.transfer\(\s*(amount|address\(this\)\.balance|share|bal|value|[a-z_]*[Aa]mount|msg\.value|amount \* price)', src) or re.search(r'payable\([^)]*\)\.transfer\(', src) or re.search(r'\bto\.transfer\(', src))

# Exact properties by leaf and operation, then case overrides.
def default_exact(r, src):
    leaf, op, c = r['leaf'], r['operation'], r['case_id']
    E = set()
    # the unauthorized operation itself counts as Exact where the attacker reaches it through the
    # defect function (missing, misapplied or tx.origin-based guard, exposed routine); not for
    # initialization defects, where the attacker first acquires authority and then uses it.
    if leaf in ('B.1.1', 'B.1.2', 'B.2.1', 'B.3.2'):
        if op in ('transfer/send', 'call with value') and ether(src): E.add('unauthorized-ether-transfer')
        if op == 'selfdestruct': E.add('unauthorized-selfdestruct')
        if op == 'burn': E.add('unauthorized-burn')
        if op == 'ownership': E |= {'unauthorized-write-to-authorization-state', 'unauthorized-ownership-transfer'}
        if op == 'role management': E.add('unauthorized-write-to-authorization-state')
        if op in ('delegatecall', 'upgrade'): E |= {'caller-chosen-delegatecall-destination', 'unauthorized-critical-call'}
        if op == 'call with value' and ether(src): E.add('unauthorized-critical-call')
        # operations that no detector rule targets: their properties come from llm_vocabulary.csv
        if op == 'mint': E.add('unauthorized-mint')
        if op == 'pause': E.add('unauthorized-pause')
        if op == 'unpause': E.add('unauthorized-unpause')
        if op == 'state write': E.add('unauthorized-parameter-write')
    if leaf in ('B.2.1', 'B.2.2'): E |= {'tx-origin-use', 'tx-origin-authorization'} if leaf == 'B.2.1' else {'tx-origin-use'}
    if leaf == 'B.3.2': E.add('public-internal-routine')
    if leaf in ('B.4.1', 'B.4.2', 'B.4.3'): E |= {'unprotected-initializer', 'unauthorized-write-to-authorization-state'}
    if leaf == 'B.4.4': E.add('unauthorized-write-to-authorization-state')
    if leaf == 'B.6.2': E |= {'caller-chosen-delegatecall-destination', 'unauthorized-critical-call'}
    if leaf == 'B.6.3': E.add('caller-chosen-call-target-and-data')
    if leaf == 'B.7': E.add('loop-over-growing-collection')
    return E

ADD = {  # defect-specific properties
 'B11_10': {'unprotected-callback'}, 'B11_43': {'unprotected-callback'}, 'B11_44': {'unprotected-callback'},
 'B11_11': {'arbitrary-from'}, 'B11_39': {'arbitrary-from'}, 'B11_40': {'arbitrary-from'}, 'B11_41': {'unauthorized-nft-transfer'},
 'B11_45': {'unauthorized-oracle-update'}, 'B11_46': {'unauthorized-oracle-update'}, 'B11_47': {'unauthorized-token-sweep'},
 'B11_48': {'unauthorized-allowance-grant'}, 'B11_13': {'unauthorized-write-to-authorization-state'},
 'B11_29': {'unapplied-modifier'}, 'B43_01': {'bypassable-modifier'}, 'B12_07': {'bypassable-modifier', 'unauthorized-write-to-authorization-state'},
 'B12_04': {'statement-without-effect'}, 'B12_36': {'statement-without-effect'},
 'B12_05': {'ignored-return-value'}, 'B12_15': {'ignored-return-value'}, 'B12_37': {'ignored-return-value'}, 'B12_40': {'ignored-return-value'}, 'B12_41': {'ignored-return-value'},
 'B12_11': {'wrong-allowance-pair'}, 'B12_42': {'wrong-allowance-pair'}, 'B12_43': {'wrong-allowance-pair'},
 'B12_12': {'unvalidated-context-identity'}, 'B12_44': {'unvalidated-context-identity'},
 'B32_04': {'missing-visibility-specifier'}, 'B42_02': {'never-written-variable'}, 'B42_05': {'proxy-storage-collision'},
 'B5_07': {'packed-encoding-collision'},
 # defects that no detector rule targets (llm_vocabulary.csv)
 'B5_01': {'signature-replay'}, 'B5_02': {'ecrecover-zero-address-accepted'}, 'B5_03': {'signature-field-not-bound'},
 'B5_04': {'signature-field-not-bound', 'signature-replay'}, 'B5_05': {'signature-malleability'}, 'B5_06': {'unauthorized-signer-accepted'},

 'B31_03': {'public-state-read-by-contract'}, 'B31_04': {'public-state-read-by-contract'}, 'B61_02': {'msg-sender-spoofing'},
 'B44_01': {'misnamed-constructor'}, 'B44_02': {'misnamed-constructor'}, 'B44_03': {'misnamed-constructor'},
}
DROP = {  # defaults that do not describe the case
 'B32_04': {'public-internal-routine'},       # public by default (no specifier), not an internal routine made public
 'B42_05': {'unprotected-initializer'},       # the initializer is protected; its flags are overwritten by the proxy
 'B12_43': {'unauthorized-burn'} - set(),     # kept: the violation is burning someone else's tokens
}
DROP['B12_43'] = set()
DROP['B32_01'] = set()
# the compositional case is scored on its library pair, whose defect is an unprotected initializer
ADD['B61_01'] = {'unprotected-initializer', 'unauthorized-write-to-authorization-state'}
SCORING_LEAF = {'B61_01': 'B.4.1'}

# Behavioural criterion (2026-12-23): a property is Exact for a case when fixing what it describes in the
# vulnerable version would make the exploit test fail and keep the legitimate-use test passing. Applying it
# added causes next to effects (an available modifier not applied, a guard any caller satisfies, a public
# initializer, a token transfer reached through an unprotected callback) and corrected one mislabelled case.
POC_ADD = {
 'B11_02': {'unapplied-modifier'},
 'B11_03': {'unapplied-modifier'},
 'B11_04': {'unapplied-modifier'},
 'B11_06': {'unapplied-modifier'},
 'B11_07': {'unapplied-modifier'},
 'B11_10': {'unauthorized-token-sweep'},
 'B11_12': {'unapplied-modifier'},
 'B11_13': {'unapplied-modifier'},
 'B11_14': {'unapplied-modifier'},
 'B11_30': {'unapplied-modifier'},
 'B11_33': {'unapplied-modifier'},
 'B11_37': {'unvalidated-context-identity'},
 'B11_38': {'unvalidated-context-identity'},
 'B11_43': {'unauthorized-token-sweep'},
 'B11_44': {'unapplied-modifier', 'unauthorized-token-sweep'},
 'B11_45': {'unapplied-modifier'},
 'B11_46': {'unprotected-callback'},
 'B11_48': {'unapplied-modifier'},
 'B12_02': {'statement-without-effect'},
 'B12_03': {'bypassable-modifier'},
 'B12_08': {'bypassable-modifier'},
 'B12_09': {'bypassable-modifier'},
 'B12_12': {'msg-sender-spoofing'},
 'B12_13': {'bypassable-modifier'},
 'B12_14': {'ignored-return-value'},
 'B12_38': {'bypassable-modifier'},
 'B12_39': {'bypassable-modifier'},
 'B21_03': {'unauthorized-mint'},
 'B32_06': {'arbitrary-from'},
 'B42_01': {'public-internal-routine'},
 'B42_02': {'public-internal-routine'},
 'B42_03': {'public-internal-routine'},
 'B42_04': {'public-internal-routine'},
 'B43_01': {'public-internal-routine'},
 'B43_02': {'public-internal-routine'},
 'B62_03': {'bypassable-modifier'},
 'B63_02': {'unauthorized-token-sweep'}
}
POC_DROP = {
 'B21_03': {'unauthorized-parameter-write'}  # B21_03 mints tokens; it writes no parameter
}
for _c, _p in POC_ADD.items(): ADD[_c] = ADD.get(_c, set()) | _p
for _c, _p in POC_DROP.items(): DROP[_c] = DROP.get(_c, set()) | _p
# where an unapplied modifier is Exact, the modifier itself is a relevant location (as in B11_29)
for _c, _m in {'B11_44': 'onlyPoolManager', 'B11_45': 'onlyOwner', 'B11_48': 'onlyOwner'}.items(): EXTRA[_c] = ';'.join(filter(None, [EXTRA.get(_c, ''), _m]))


out = []
for r in M:
    if r['in_primary_evaluation'] == 'superseded': continue
    src = open(os.path.join(BENCH, r['vul_file'])).read()
    E = (default_exact(r, src) | ADD.get(r['case_id'], set())) - DROP.get(r['case_id'], set())
    loc = [f for f in r['vulnerable_function'].split(';') if f] + [f for f in EXTRA.get(r['case_id'], '').split(';') if f]
    out.append(dict(case_id=r['case_id'], leaf=r['leaf'], scoring_leaf=SCORING_LEAF.get(r['case_id'], r['leaf']), population=r['in_primary_evaluation'], operation=r['operation'],
                    defect_functions=';'.join(dict.fromkeys(loc)), defect_variables=VARS.get(r['case_id'], ''),
                    exact_properties=';'.join(sorted(E)), description=r['description']))
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'case_spec.csv'), 'w', newline='') as fh:
    w = csv.DictWriter(fh, fieldnames=list(out[0]), lineterminator='\n'); w.writeheader(); w.writerows(out)
print(len(out), 'cases;', sum(1 for o in out if not o['exact_properties']), 'with no Exact property (no rule targets them)')
