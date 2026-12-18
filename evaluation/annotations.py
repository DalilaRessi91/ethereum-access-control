"""Case-level annotation inputs for the revised measurement (README.md, "Evaluation criteria").

RULE_PROP: the property each access-control-related rule reports (D4 is in
RULE_CLASS). The property is what the rule says it found, independently of how
it finds it.

CASE_DEFECT: for every test case,
  exact   = properties whose report matches the intended defect,
  partial = properties related to it but not the defect itself (construct only,
            different mechanism at the right place),
  sinks   = functions that are the exploit's sink (a matching ether/selfdestruct/
            delegatecall report there is `partial`),
  ambiguous = reason, if the annotation is a judgement call to review.
Locations of the defect: the vulnerable functions of manifest.csv (DLT examples:
DLT_META) plus EXTRA_LOC; state variables in DEFECT_VARS.
"""

# property tags
ETH = "unguarded ether transfer"
SD = "unguarded selfdestruct"
FROM = "arbitrary from in transferFrom"
ORIGIN_AUTH = "tx.origin in an authorization check"
ORIGIN = "use of tx.origin"
DCDEST = "delegatecall to a caller-controlled destination"
CALLTD = "call with caller-controlled target and calldata"
LOOP = "unbounded loop"
CALLLOOP = "external calls inside a loop"
INIT = "unprotected initializer"
MALL = "ecrecover signature malleability"
VIS = "missing visibility specifier"
PRIV = "private state does not hide data"
ACITEM = "unguarded write to an access-control variable"
SENS = "sensitive operation without access check"
MOD = "bypassable modifier"
STORE = "arbitrary storage write"
GENERIC = "generic class label"
UPGD = "destructible upgradeable logic contract"
PROTV = "write to a variable annotated as protected"
CALLBACK = "unprotected callback"
OWNX = "unrestricted ownership transfer"

RULE_PROP = {
    ("slither", "arbitrary-send-eth"): ETH, ("slither", "suicidal"): SD,
    ("slither", "arbitrary-send-erc20"): FROM, ("slither", "arbitrary-send-erc20-permit"): FROM,
    ("slither", "tx-origin"): ORIGIN_AUTH, ("slither", "controlled-delegatecall"): DCDEST,
    ("slither", "calls-loop"): CALLLOOP, ("slither", "unprotected-upgrade"): UPGD,
    ("slither", "protected-vars"): PROTV,
    ("mythril", "SWC-105 Unprotected Ether Withdrawal"): ETH, ("mythril", "SWC-106 Unprotected Selfdestruct"): SD,
    ("mythril", "SWC-112 Delegatecall to user-supplied address"): DCDEST,
    ("mythril", "SWC-115 Dependence on tx.origin"): ORIGIN_AUTH,
    ("mythril", "SWC-124 Write to an arbitrary storage location"): STORE,
    ("aderyn", "eth-send-unchecked-address"): ETH, ("aderyn", "arbitrary-transfer-from"): FROM,
    ("aderyn", "tx-origin-used-for-auth"): ORIGIN_AUTH, ("aderyn", "unprotected-initializer"): INIT,
    ("aderyn", "delegate-call-unchecked-address"): DCDEST, ("aderyn", "ecrecover"): MALL,
    ("semgrep", "delegatecall-to-arbitrary-address"): DCDEST, ("semgrep", "arbitrary-low-level-call"): CALLTD,
    ("semgrep", "accessible-selfdestruct"): SD, ("semgrep", "bad-transferfrom-access-control"): FROM,
    ("semgrep", "uniswap-callback-not-protected"): CALLBACK, ("semgrep", "unrestricted-transferownership"): OWNX,
    ("solhint", "avoid-tx-origin"): ORIGIN, ("solhint", "func-visibility"): VIS, ("solhint", "state-visibility"): VIS,
    ("smartcheck", "SOLIDITY_TX_ORIGIN"): ORIGIN, ("smartcheck", "SOLIDITY_VISIBILITY"): VIS,
    ("smartcheck", "SOLIDITY_PRIVATE_MODIFIER_DONT_HIDE_DATA"): PRIV, ("smartcheck", "SOLIDITY_GAS_LIMIT_IN_LOOPS"): LOOP,
    ("smartcheck", "SOLIDITY_TRANSFER_IN_LOOP"): CALLLOOP,
    ("wake", "tx-origin"): ORIGIN, ("wake", "unprotected-selfdestruct"): SD, ("wake", "unsafe-delegatecall"): DCDEST,
    ("achecker", "violated-ac-check"): ACITEM, ("achecker", "violated-ac-item-change"): ACITEM,
    ("achecker", "missing-ac-item-change"): ACITEM, ("achecker", "missing-ac-check"): SENS,
    ("somo", "bypassable-modifier"): MOD,
    ("mando", "access_control"): GENERIC, ("mando-hgt", "access_control"): GENERIC,
    ("mando", "denial_of_service"): GENERIC, ("mando-hgt", "denial_of_service"): GENERIC,
    ("ccc", "Access_control_enforcement_through_transactions_origin_is_vulnerable_to_phishing_attacks"): ORIGIN_AUTH,
    ("ccc", "Missing_Access_Control_to_Selfdestruct"): SD,
    ("ccc", "No_whitelisting_of_calls_proxied_to_another_contract"): DCDEST,
    ("ccc", "Non_constructor_function_insufficiently_restricts_writes_to_to_access_control_variables"): ACITEM,
    ("ccc", "Operation_may_lead_to_a_denial_of_essential_contract_function"): LOOP,
}

# Class of the property each rule analyses, and how it was established per tool
PROVENANCE = {"slither": "source", "mythril": "source", "semgrep": "source", "solhint": "source",
              "smartcheck": "source", "wake": "source", "achecker": "source", "somo": "source",
              "aderyn": "inferred", "mando": "not inspected", "mando-hgt": "not inspected", "ccc": "documented"}
CLASS = {ETH: "AUTH", SD: "AUTH", FROM: "AUTH", ORIGIN_AUTH: "AUTH", ACITEM: "AUTH", SENS: "AUTH", MOD: "AUTH",
         INIT: "AUTH", STORE: "AUTH", UPGD: "AUTH", PROTV: "AUTH", CALLBACK: "AUTH", OWNX: "AUTH", ORIGIN: "STRUCT", DCDEST: "STRUCT", CALLTD: "STRUCT", LOOP: "STRUCT",
         CALLLOOP: "STRUCT", MALL: "STRUCT", VIS: "STRUCT", PRIV: "STRUCT", GENERIC: "GENERIC"}
# DCDEST is AUTH for Slither/Mythril (they also check the caller) and STRUCT elsewhere
CLASS_OVERRIDE = {("slither", DCDEST): "AUTH", ("mythril", DCDEST): "AUTH"}

INITP = {INIT, ACITEM}
# Properties are assigned per case: a property is listed only if a report of it
# would describe this case's defect (ACITEM only where the written variable is
# compared with the caller elsewhere; SENS only for CALL/DELEGATECALL/SELFDESTRUCT
# with a caller-controlled argument; MOD only where the guard is a custom modifier).

def C(exact, partial=(), sinks=(), ambiguous=""):
    return dict(exact=set(exact), partial=set(partial), sinks=set(sinks), ambiguous=ambiguous)

CASE_DEFECT = {
 # ---- B.1.1 -----------------------------------------------------------
 "B11_01": C({ACITEM, OWNX}, sinks={"withdraw"}),
 "B11_02": C(set()), "B11_03": C(set()),
 "B11_04": C(set(), sinks={"collectFees"}),
 "B11_05": C({ETH, SENS}), "B11_06": C({ACITEM}),
 "B11_07": C({SENS}, {DCDEST}, sinks={"fallback"}),
 "B11_08": C(set()), "B11_09": C({SD, SENS}),
 "B11_10": C({CALLBACK}), "B11_11": C({FROM}),
 "B11_12": C(set(), sinks={"claim"}), "B11_13": C({ACITEM}), "B11_14": C(set(), sinks={"borrow"}),
 # ---- B.1.2 -----------------------------------------------------------
 "B12_01": C({ACITEM}), "B12_02": C({ACITEM}),
 "B12_03": C({ACITEM, MOD}, ambiguous="a modifier whose condition admits anyone: whether SoMo's 'bypassable' covers it"),
 "B12_04": C({ACITEM, MOD}, ambiguous="a modifier that never reverts: whether SoMo's 'bypassable' covers it"),
 "B12_05": C(set(), {ETH, SENS}), "B12_06": C(set(), {ETH, SENS}, ambiguous="identity from a parameter reported as an unguarded transfer"),
 "B12_07": C({ACITEM}), "B12_08": C({ACITEM}),
 # ---- B.2 -------------------------------------------------------------
 "B21_01": C({ORIGIN_AUTH, ORIGIN}, {ETH}), "B21_02": C({ORIGIN_AUTH, ORIGIN}),
 "B21_03": C({ORIGIN_AUTH, ORIGIN}), "B21_04": C({ORIGIN_AUTH, ORIGIN}),
 "B22_01": C({ORIGIN}, {ORIGIN_AUTH}, ambiguous="tx.origin used as the debited account, reported as authentication"),
 "B22_02": C({ORIGIN}, {ORIGIN_AUTH}), "B22_03": C({ORIGIN}, {ORIGIN_AUTH}),
 # ---- B.3 -------------------------------------------------------------
 "B31_01": C({PRIV}, {ACITEM}, sinks={"withdraw"}, ambiguous="whether 'private does not hide data' is the B.3.1 defect depends on the B.3.1 definition"),
 "B31_02": C({PRIV}, ambiguous="as B31_01"),
 # B31_03: a public counter read on-chain in the same transaction; no evaluated rule reports
 # this property (explicit-visibility rules require a missing keyword; SmartCheck's rule flags
 # private variables, i.e. the fix)
 "B31_03": C(set()),
 "B32_01": C(set()), "B32_02": C({ACITEM}, sinks={"release"}), "B32_03": C(set(), {DCDEST}, sinks={"fallback"}),
 "B32_04": C({VIS, ACITEM}, sinks={"withdraw"}),
 # ---- B.4 -------------------------------------------------------------
 "B41_01": C(INITP, sinks={"sweep"}), "B41_02": C(INITP, sinks={"withdraw"}), "B41_03": C(INITP),
 "B42_01": C(INITP, sinks={"emergencyWithdraw"}), "B42_02": C(INITP), "B42_03": C(INITP),
 "B42_04": C(INITP, sinks={"withdraw"}),
 "B43_01": C(INITP | {MOD}, sinks={"withdraw"}), "B43_02": C(INITP, sinks={"withdraw"}),
 "B44_01": C({ACITEM, INIT}, sinks={"withdraw"}), "B44_02": C({ACITEM, INIT}, sinks={"withdraw"}),
 "B44_03": C({ACITEM, INIT}, sinks={"withdraw"}),
 # ---- B.5 -------------------------------------------------------------
 "B5_01": C(set(), {ETH}), "B5_02": C(set()), "B5_03": C(set(), {ETH}), "B5_04": C(set(), {ETH}),
 "B5_05": C({MALL}, {ETH}),
 # ---- B.6 -------------------------------------------------------------
 "B61_01": C(set(), {DCDEST, INIT}, sinks={"withdraw"}, ambiguous="the exploited pieces are the forwarding and the library's unprotected initializer"),
 "B61_02": C(set(), {DCDEST}),
 "B62_01": C({DCDEST, SENS}, sinks={"withdraw"}), "B62_02": C({DCDEST, SENS}),
 "B63_01": C({CALLTD, SENS}), "B63_02": C({CALLTD, SENS}),
 # ---- B.7 -------------------------------------------------------------
 "B7_01": C({LOOP}), "B7_02": C({LOOP}, {CALLLOOP}), "B7_03": C({LOOP}, {CALLLOOP}),
 # ---- v1 DLT examples --------------------------------------------------
 "v1_arbitrary_to": C({DCDEST, SENS}),
 "v1_forward_msg_data": C(set(), {DCDEST, INIT}, ambiguous="not exploitable as written"),
 "v1_dos_gas": C({LOOP}, {CALLLOOP}, ambiguous="not exploitable as written"),
 "v1_re_inherit": C(INITP), "v1_re_initialized": C(INITP),
 "v1_uninitialized": C({INIT, ACITEM}, ambiguous="not exploitable as written"),
 "v1_wrong_constructor": C({ACITEM, INIT}),
 "v1_incorrect_guard": C({ACITEM}), "v1_missing_revert": C({ACITEM}), "v1_missing_guard": C({ACITEM, MOD}),
 "v1_replay": C(set(), {ETH}, ambiguous="exploitable only through the zero-address signer"),
 "v1_tx_as_sender": C({ORIGIN}, {ORIGIN_AUTH}), "v1_tx_authorization": C({ORIGIN_AUTH, ORIGIN}, {ETH}),
 "v1_function_visibility": C({INIT, ACITEM}, ambiguous="the DLT files it as B.3.2; the exploited defect is a public initializer"),
 "v1_variable_visibility": C({PRIV}, {ETH}, ambiguous="as B31_01"),
}


# State variables that carry the defect (B.3.1-style cases): a finding located at a
# state-variable declaration is at the defect only if that line declares one of these.
DEFECT_VARS = {
    "B31_01": {"recoveryCode", "recoveryCodeHash"}, "B31_02": {"codes", "codeHashes"},
    "v1_variable_visibility": {"secretNum"}, "B31_03": {"count"},
}

# Ground-truth assignments found not defensible against the published taxonomy.
# They stay in the benchmark (contracts and raw results unchanged); tables report
# aggregates with and without them.
DISPUTED = {
    "B31_01": "exploits the confidentiality of contract storage (a private secret read off-chain); "
              "DLT Section 5.3 states that visibility does not guarantee confidentiality, and the attack "
              "works identically with public or private, so the pair does not illustrate wrong state-variable visibility (B.3.1)",
    "B31_02": "same as B31_01 (private codes in a mapping read from storage)",
}


# ---------------------------------------------------------------------------
# Test cases and defect locations
# ---------------------------------------------------------------------------
import csv, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# DLT examples: (leaf, functions where the defect sits, exploitable as written)
DLT_META = {
 "v1_arbitrary_to": ("B.6.2", ["delegate"], True),
 "v1_forward_msg_data": ("B.6.1", ["fallback"], False),
 "v1_dos_gas": ("B.7", ["revokeAll", "addMember"], False),
 "v1_re_inherit": ("B.4.3", ["initialize", "initializeDerived"], True),
 "v1_re_initialized": ("B.4.2", ["initialize"], True),
 "v1_uninitialized": ("B.4.1", ["setOwner", "constructor"], False),
 "v1_wrong_constructor": ("B.4.4", ["MyContrac"], True),
 "v1_incorrect_guard": ("B.1.2", ["privileged"], True),
 "v1_missing_revert": ("B.1.2", ["privileged"], True),
 "v1_missing_guard": ("B.1.1", ["privileged"], True),
 "v1_replay": ("B.5", ["payWithSig"], True),
 "v1_tx_as_sender": ("B.2.2", ["transferTo", "_transfer"], True),
 "v1_tx_authorization": ("B.2.1", ["withdraw"], True),
 "v1_function_visibility": ("B.3.2", ["initialize"], True),
 "v1_variable_visibility": ("B.3.1", ["guess"], True),
}


# Where the defect physically sits when it is not (only) in the entry function:
# modifiers, helpers, library functions reached through delegatecall.
EXTRA_LOC = {
    "B21_02": ["onlyOwner"], "B12_03": ["onlyOperator"], "B12_04": ["onlyOwner"],
    "B12_05": ["_isAdmin"], "B61_01": ["initWallet"], "B61_02": ["_msgSender", "transfer"],
    "B22_01": ["transfer"], "B43_02": ["initialize"], "v1_forward_msg_data": ["initWallet"],
    "v1_tx_as_sender": ["_transfer"],
}


def family(leaf):
    return leaf.split(".")[0] + "." + leaf.split(".")[1]


def load_cases():
    cases = {}
    for iid, (leaf, fns, expl) in DLT_META.items():
        cases[iid] = dict(dataset="dlt", case=iid, kind="vul", leaf=leaf, functions=fns + EXTRA_LOC.get(iid, []), exploitable=expl)
    for m in csv.DictReader(open(os.path.join(ROOT, "benchmark", "manifest.csv"))):
        fns = [f.split("(")[0] for f in m["vulnerable_function"].replace("/", ";").split(";")] + EXTRA_LOC.get(m["case_id"], [])
        for kind in ("vul", "safe"):
            cases[f'{m["case_id"]}_{kind}'] = dict(dataset="pairs", case=m["case_id"], kind=kind, leaf=m["leaf"],
                                                  functions=fns, exploitable=(kind == "vul"), operation=m["operation"])
    return cases
