# Extended Table 9 — detector rules vs taxonomy vs benchmark (internal)

Status: draft for discussion. Scoring, benchmark and paper are unchanged.

## What this is

Starting point: the complete rule catalogues of the evaluated tool versions, extracted from the
`ac-artifact` image (Slither 0.11.6, Mythril 0.24.8, Aderyn 0.6.8, Semgrep rules 1.131.0-1.2.1,
Solhint 6.0.0, SmartCheck 2.0, Wake 5.0.0), plus AChecker, SoMo, Mando and CCC. About 410 rules in total
(Solana and Cairo Semgrep rules excluded). 97 rules are listed below because they are, or might be,
related to access control; the other 312 are in `excluded_rules.csv` with their titles, so the
selection can be checked.

For each rule: the property it actually checks (from source where available), the evidence class,
the leaf it can speak to, the benchmark cases on which its trigger condition holds, and where it
fired (D = vulnerable only, B = both versions, S = safe only).

Evidence classes:
- **AUTH**: the condition is an authorization property (who may perform which operation).
- **STRUCT**: recognises a construct that a leaf uses; no authorization reasoning.
- **GEN**: a generic property (unchecked return, uninitialized variable, unused modifier) that
  coincides with a leaf only in particular cases.
- **POLICY**: an access-control design or robustness concern with no leaf in the taxonomy.
- **UNREL**: looks related, but the implemented property is not access control.
- **LABEL**: contract-level class label.

Counts: AUTH 38, STRUCT 29, GEN 11, UNREL 11, POLICY 6, LABEL 2.

## Check 1 — completeness: relevant rules missing from the scoring

The scoring map used before this review contained 51 rules. Rules below fired on
case code, are AUTH/STRUCT/GEN, and are not in the map, so their findings are currently dropped:

| Tool | Rule | Class | Leaf | Fired |
|---|---|---|---|---|
| slither | `uninitialized-state` | GEN | B.4.2 when the variable is a one-time flag; B.4.1 when it is the owner | D: B42_02 |
| slither | `unused-return` | GEN | B.1.2 (unenforced outcome) when the call is the authorization check | B: B63_01 |
| mythril | `SWC-104 Unchecked return value` | GEN | B.1.2 (unenforced outcome) when the call is the authorization call | D: B12_15 |
| mythril | `SWC-113 Multiple calls in a single transaction` | STRUCT | B.7 (call failure, not gas) | D: B7_02; B: B12_15,B12_33,B5_04,B62_02,B63_03; S: B11_35 |
| aderyn | `unchecked-return` | GEN | B.1.2 (unenforced outcome) | D: B12_05; B: B11_10,B11_11,B62_02,B63_01,B63_03 |
| aderyn | `costly-loop` | STRUCT | B.7 | D: B7_01; B: B42_03,B7_03,B7_04 |
| aderyn | `selfdestruct` | STRUCT | B.1.1/B.1.2 (selfdestruct operation present) | B: B11_09,B11_27,B12_14,B12_26 |
| semgrep | `erc20-public-burn` | AUTH (pattern) | B.1.1 (burn) | D: B11_23 |
| semgrep | `missing-assignment` | GEN | B.1.2 (unenforced outcome) | D: B12_04,B12_36 |
| solhint | `avoid-low-level-calls` | STRUCT | B.6.x construct | B: 15 pairs |
| smartcheck | `SOLIDITY_UNCHECKED_CALL` | GEN | B.1.2 (unenforced outcome) | B: 7 pairs |
| wake | `unchecked-return-value` | GEN | B.1.2 (unenforced outcome) | D: B12_05; B: B11_10,B11_11,B62_02,B63_01,B63_03 |
| wake | `unused-modifier` | GEN | B.1.1 (guard defined, not applied) | D: B11_29 |
| ccc | `Non constructor function insufficiently restricts writes to to access control variables` | AUTH | B.1.1 / B.4.x | B: B41_02,B61_01 |
| ccc | `Operation may lead to a denial of essential contract function.` | STRUCT | B.7 (if gas) | B: B7_03 |

The CCC rows are in the map under underscore names; the outputs use spaces, so they never match.
Most entries are GEN: they become evidence only where the generic property is the designated
defect (e.g. Mythril SWC-104 on B12_15, Slither `uninitialized-state` on B42_02, Wake
`unused-modifier` on B11_29), and are unrelated elsewhere (e.g. `unchecked-return` on ordinary token
transfers). Adding them needs case-level conditions, not a blanket mapping.

## Check 2 — semantic correctness of the current mapping

- The map contains no UNREL or POLICY rule except the Mando labels (correctly "not assessable").
- Points where the documented and implemented property differ, already reflected in the table:
  Slither's guard model counts any `msg.sender` comparison as protection (blind to B.1.2
  predicates); every delegatecall rule analyses only the destination (cannot speak to B.6.1);
  Mythril SWC-107 is a reentrancy/gas check; Aderyn's semantics are inferred from outputs only;
  SmartCheck `PRIVATE_MODIFIER_DONT_HIDE_DATA` matches the excluded B.3.1 pairs, not the retained ones.
- Mythril SWC-105/106 are semantic (attacker gains ether / reaches selfdestruct): they do not
  distinguish how the guard fails, so they speak to B.1.1 and B.1.2 alike. Slither
  `arbitrary-send-eth` and Aderyn `eth-send-unchecked-address` are syntactic and are not.
  This is the factual basis for the B.1.2 question below.

## Check 3 — does the benchmark contain what each rule claims to detect?

**Rules whose trigger excludes some or all of the benchmark cases of their leaf** (the rule is
relevant to the leaf, but the benchmark's manifestation is not the one the rule looks for):

- slither `tx-origin` (B.2.1): B21_01, B21_03, B21_05 (B21_02 modifier, B21_04 mixed are outside the trigger).
- slither `unused-return` (B.1.2 (unenforced outcome) when the call is the authorization check): B12_05/B12_15/B12_37 use internal helpers or low-level calls: outside the trigger.
- semgrep `erc20-public-burn` (B.1.1 (burn)): B11_23 (B11_03 burnFrom is outside the pattern).
- semgrep `bad-transferfrom-access-control` (B.1.1 (arbitrary from)): B11_11 has a from parameter but no to parameter: outside the pattern.
- semgrep `redacted-cartel-custom-approval-bug` (B.1.2 (authorization source)): B12_11 (OZ _spendAllowance form, outside the pattern).
- semgrep `tecra-coin-burnfrom-bug` (B.1.2 (authorization source)): B12_11 (OZ form, outside the pattern).
- semgrep `thirdweb-vulnerability` (B.6.1): B61_02 is self-contained (no imports): outside the trigger.
- semgrep `uniswap-callback-not-protected` (B.1.1 (callback)): B11_10 (flashCallback name, outside the pattern).
- semgrep `openzeppelin-ecdsa-recover-malleable` (B.5 (malleability)): B5_05 uses raw ecrecover: outside the trigger.
- solhint `constructor-syntax` (B.4.4): B44_01-03 (0.4.24): the misnamed function is not recognised as a constructor, so the vul files are outside the trigger.
- smartcheck `SOLIDITY_UNCHECKED_CALL` (B.1.2 (unenforced outcome)): B12_15 uses staticcall, outside the pattern.

One observation of design relevance: the operation-axis pairs put the operation in an internal
helper. Intraprocedural pattern rules (Semgrep) cannot connect the unguarded entry point with the
operation in the helper (e.g. `accessible-selfdestruct` on B11_27). This disadvantages pattern
tools on that axis by construction; it should be stated, or the axis results reported with it.

**Manifestations that no benchmark case represents** (candidate gaps):

- slither `unprotected-upgrade` → B.4.1 (implementation contract): GAP: no uninitialized implementation that can be destroyed or redirected (Parity-library manifestation of B.4.1 on an OZ-style logic contract)
- slither `shadowing-state` → B.4.3 / B.1.2 (guard reads a never-assigned owner): GAP: no shadowed-owner case; taxonomy placement to decide (inheritance vs misapplied guard)
- aderyn `state-variable-shadowing` → B.4.3 / B.1.2: same GAP as Slither shadowing-state
- aderyn `abi-encode-packed-hash-collision` → B.5 (incomplete binding): GAP: no B.5 case where two different authorizations hash to the same message
- semgrep `proxy-storage-collision` → B.6.1 (storage lent to the delegate): GAP? storage collision overwriting the owner slot; relates to the storage-vs-identity observation on B.6
- semgrep `encode-packed-collision` → B.5 (incomplete binding): same GAP as Aderyn abi-encode-packed-hash-collision

**Access-control concerns outside the taxonomy** (POLICY): privilege concentration (Aderyn
`centralization-risk`, SmartCheck `OVERPOWERED_ROLE`), one-step ownership transfer (Semgrep
`use-ownable2step`), missing events on role changes (Slither `events-access`), zero-address
owner/role (Slither `missing-zero-check`, Aderyn `state-no-address-check`). None is a violation of
an authorization policy; all fire on correct code. Proposal: declare them out of scope in the paper
and never count them as evidence for a leaf, on the vulnerable or safe version, for tools and LLMs.

## Decisions for the authors

1. Candidate gaps above: add a case, or state the limitation (each is one sentence).
2. Where to place a shadowed owner (B.4.3 or B.1.2), if added.
3. B.1.2: the table shows which rules can speak to B.1.2 by construction (semantic ones, and GEN
   rules where the generic property is the defect). Exact/partial for B.1.2 can be decided per rule
   from this, instead of a blanket promotion or demotion.
4. The pattern-tool disadvantage on the operation axis.

## Is the flagged condition, alone, a vulnerability?

Question applied to every rule above that is access control or possibly so: if a contract contains
only the condition the rule flags, can a PoC exploit it? *yes* = the flagged condition is itself the
vulnerability; *only if* = it is exploitable only under an extra condition, and that extra condition
is the actual defect; *no* = it is never an access-control exploit on its own.


### yes

- slither `suicidal` — anyone calls the function and destroys the contract
- slither `arbitrary-send-erc20` — anyone moves tokens of any user who approved the contract (approval is the contract's normal use)
- slither `protected-vars` — the annotation states the policy; a write without the named protection violates it
- slither `unprotected-upgrade` — anyone initializes the logic contract and reaches selfdestruct/delegatecall, breaking every proxy that uses it
- slither `controlled-delegatecall` — the attacker's code runs in the contract's storage (overwrite owner, selfdestruct)
- mythril `SWC-105 Unprotected Ether Withdrawal` — the reported transaction sequence is itself the exploit
- mythril `SWC-106 Unprotected Selfdestruct` — the reported transaction sequence is itself the exploit
- mythril `SWC-112 Delegatecall to user-supplied address` — the attacker chooses the code that runs in the contract's storage
- aderyn `arbitrary-transfer-from` — anyone moves tokens of any user who approved the contract
- aderyn `tx-origin-used-for-auth` — the rule targets authorization uses; phishing through a contract the owner calls
- aderyn `delegate-call-unchecked-address` — the attacker chooses the code that runs in the contract's storage
- semgrep `erc20-public-burn` — anyone burns other accounts' tokens
- semgrep `unrestricted-transferownership` — anyone takes ownership
- semgrep `bad-transferfrom-access-control` — anyone moves tokens of users who approved the contract
- semgrep `erc721-arbitrary-transferfrom` — anyone moves other owners' NFTs
- semgrep `erc20-public-transfer` — anyone moves other accounts' tokens
- semgrep `redacted-cartel-custom-approval-bug` — the caller spends an allowance granted to someone else
- semgrep `tecra-coin-burnfrom-bug` — the caller burns tokens using an allowance in the wrong direction
- semgrep `accessible-selfdestruct` — anyone destroys the contract and chooses the beneficiary
- semgrep `delegatecall-to-arbitrary-address` — the attacker chooses the code that runs in the contract's storage
- semgrep `superfluid-ctx-injection` — a crafted context impersonates another account
- semgrep `uniswap-callback-not-protected` — anyone calls the callback and makes the contract pay
- semgrep `uniswap-v4-callback-not-protected` — anyone calls the callback and makes the contract pay
- semgrep `oracle-price-update-not-restricted` — anyone sets the price
- semgrep `sense-missing-oracle-access-control` — anyone updates the oracle
- semgrep `compound-sweeptoken-not-restricted` — anyone sweeps tokens (in Compound, the underlying)
- semgrep `rigoblock-missing-access-control` — anyone sets allowances on the pool's tokens
- semgrep `public-transfer-fees-supporting-tax-tokens` — anyone moves tokens through the internal routine
- wake `unprotected-selfdestruct` — anyone destroys the contract
- achecker `violated-ac-check` — the attacker writes the authorization variable, then passes the check
- achecker `violated-ac-item-change` — the attacker writes the authorization variable
- achecker `missing-ac-check` — the attacker reaches the call/selfdestruct with a chosen critical argument
- somo `bypassable-modifier` — the attacker writes the state the modifier reads, then passes it
- ccc `Non constructor function insufficiently restricts writes to to access control variables` — the attacker writes the authorization variable

### only if

- slither `arbitrary-send-eth` — the ether sent is not owed to the caller (a withdraw(to) of the caller's own balance is safe and partly exempted by the rule)
- slither `arbitrary-send-erc20-permit` — a victim's permit signature or allowance can be used by someone else and the tokens reach a caller-chosen destination
- slither `tx-origin` — the condition is an authorization check (then phishing through a contract the owner calls); tx.origin in a non-authorization condition is not exploitable
- slither `costly-loop` — the collection can grow through unprivileged actions and the loop is in a privileged operation
- slither `uninitialized-state` — the variable is a one-time flag or an authorization variable whose default value lets callers in; an owner left at address(0) only locks everyone out
- slither `unused-return` — the ignored value is the authorization decision
- slither `gelato-unprotected-randomness` — requesting randomness is a privileged action in the policy (timing a draw)
- mythril `SWC-115 Dependence on tx.origin` — the branch is an authorization decision
- mythril `SWC-104 Unchecked return value` — the unchecked call is the authorization check
- aderyn `eth-send-unchecked-address` — the ether sent is not owed to the caller
- aderyn `unprotected-initializer` — the routine writes privileged state (owner, roles); with no guard at all it is callable again at any time
- aderyn `ecrecover` — the signature bytes, not the signed message, are used as the replay identifier
- aderyn `unchecked-return` — the ignored value is the authorization decision
- aderyn `costly-loop` — the collection can grow through unprivileged actions and the loop is in a privileged operation
- aderyn `abi-encode-packed-hash-collision` — the hash is a signed authorization and the colliding encoding authorizes a different action
- semgrep `arbitrary-low-level-call` — the contract holds authority worth abusing: token balances, users' approvals, roles in other contracts
- semgrep `missing-assignment` — the statement without effect is the authorization comparison
- semgrep `thirdweb-vulnerability` — a trusted forwarder is configured and multicall delegatecalls user data without re-appending the sender (vulnerable OZ versions)
- semgrep `proxy-storage-collision` — the colliding slot holds authorization state and an unprivileged path writes it
- semgrep `openzeppelin-ecdsa-recover-malleable` — the signature bytes are used as the replay identifier
- semgrep `encode-packed-collision` — the hash is a signed authorization and the colliding encoding authorizes a different action
- solhint `avoid-tx-origin` — tx.origin authorizes (B.2.1) or attributes an action (B.2.2)
- solhint `func-visibility` — Solidity < 0.5 and the function was meant to be internal and performs a privileged operation
- smartcheck `SOLIDITY_TX_ORIGIN` — tx.origin authorizes or attributes an action
- smartcheck `SOLIDITY_VISIBILITY` — Solidity < 0.5 and the function was meant to be internal and performs a privileged operation
- smartcheck `SOLIDITY_GAS_LIMIT_IN_LOOPS` — the collection can grow through unprivileged actions and the loop is in a privileged operation
- smartcheck `SOLIDITY_UNCHECKED_CALL` — the unchecked call is the authorization check
- wake `tx-origin` — tx.origin authorizes or attributes an action
- wake `unsafe-delegatecall` — the destination can be influenced by an unprivileged caller (Wake also flags destinations set by the owner)
- wake `unchecked-return-value` — the ignored value is the authorization decision
- wake `unused-modifier` — a function that should apply the modifier performs a privileged operation without it (that is B.1.1 itself)
- ccc `No whitelisting of calls proxied to another contract` — the forwarded-to code contains a function that grants authority (B61_01: the library's initializer)
- ccc `Operation may lead to a denial of essential contract function.` — the cause is gas and the blocked function is privileged

### no

- slither `calls-loop` — a reverting callee blocks the loop: denial of service, not gas, and not an unauthorized action
- slither `shadowing-state` — the base modifier reads a never-assigned owner and rejects everyone: the owner is locked out, nobody unauthorized gets in
- slither `reused-constructor` — happens at deployment, under the deployer's control
- slither `events-access` — only monitoring is affected
- slither `missing-zero-check` — only an authorized caller can set the zero address; it harms itself
- mythril `SWC-113 Multiple calls in a single transaction` — denial of service when one call fails, not an unauthorized action
- aderyn `selfdestruct` — presence of selfdestruct; whether it is protected is not assessed
- aderyn `state-variable-shadowing` — as Slither shadowing-state: the owner is locked out
- aderyn `centralization-risk` — a correctly restricted privileged function
- aderyn `state-no-address-check` — only an authorized caller can set a bad address
- semgrep `use-ownable2step` — a one-step transfer is done by the owner itself
- solhint `state-visibility` — the default is internal
- solhint `constructor-syntax` — a correctly named old-style constructor is a constructor; the B.4.4 defect is when the name does not match, which this rule does not see
- solhint `avoid-low-level-calls` — presence of a low-level call
- smartcheck `SOLIDITY_PRIVATE_MODIFIER_DONT_HIDE_DATA` — a readable private value is a confidentiality issue; it is exploitable only if the value is a secret that authorizes something, which is the case we excluded from B.3.1
- smartcheck `SOLIDITY_TRANSFER_IN_LOOP` — a reverting recipient blocks the loop: denial of service, not gas
- smartcheck `SOLIDITY_OVERPOWERED_ROLE` — a correctly restricted privileged function

## Full table

| Tool | Rule | Prov. | Implemented property | Class | Alone exploitable | Condition / reason | Leaf | Cases in trigger | Fired | In scoring | Note |
|---|---|---|---|---|---|---|---|---|---|---|---|
| slither | arbitrary-send-eth | src | ether sent to a caller-influenced destination in a function with no msg.sender condition and no onlyOwner-named modifier; ecrecover/msg.sender-indexing/transferFrom exempt | AUTH | only if | the ether sent is not owed to the caller (a withdraw(to) of the caller's own balance is safe and partly exempted by the rule) | B.1.1 (ether) | B.1.1/B.1.2 cases that send ether to a parameter | D: B11_05,B11_38,B21_01; B: 31 pairs | yes | weak guard model: any msg.sender comparison counts as protection, so B.1.2 predicates hide the defect |
| slither | suicidal | src | public function reaching selfdestruct that is not protected (same weak guard model) | AUTH | yes | anyone calls the function and destroys the contract | B.1.1 (selfdestruct) | B11_27 (+ B12_14, B12_26 for B.1.2) | D: B11_27; B: B12_14 | yes |  |
| slither | arbitrary-send-erc20 | src | transferFrom whose from is not data-dependent on msg.sender/this | AUTH | yes | anyone moves tokens of any user who approved the contract (approval is the contract's normal use) | B.1.1 (arbitrary from) | B11_11 | B: B11_11 | yes | a require(from == msg.sender) creates no data dependency, so safe twins are also flagged |
| slither | arbitrary-send-erc20-permit | src | as above with permit | AUTH | only if | a victim's permit signature or allowance can be used by someone else and the tokens reach a caller-chosen destination | B.1.1 / B.5 | none | never | yes | no permit-based arbitrary-from case in the benchmark |
| slither | protected-vars | src | write to a variable annotated @custom:security write-protection by a function lacking the named protection | AUTH | yes | the annotation states the policy; a write without the named protection violates it | B.1.1 | none (needs source annotations) | never | yes | cannot fire on unannotated code; not a benchmark gap |
| slither | unprotected-upgrade | src | upgradeable logic contract (initializer modifier) whose constructor does not disable initializers and whose initialize-written state lets anyone reach selfdestruct/delegatecall | AUTH | yes | anyone initializes the logic contract and reaches selfdestruct/delegatecall, breaking every proxy that uses it | B.4.1 (implementation contract) | none | never | yes | GAP: no uninitialized implementation that can be destroyed or redirected (Parity-library manifestation of B.4.1 on an OZ-style logic contract) |
| slither | tx-origin | src | tx.origin read in an if/require of a function (modifiers not visited) not also reading msg.sender | AUTH | only if | the condition is an authorization check (then phishing through a contract the owner calls); tx.origin in a non-authorization condition is not exploitable | B.2.1 | B21_01, B21_03, B21_05 (B21_02 modifier, B21_04 mixed are outside the trigger) | D: B21_01,B21_03,B21_05,B22_01 | yes |  |
| slither | controlled-delegatecall | src | delegatecall destination tainted by a parameter in an unprotected function; calldata not analysed | STRUCT | yes | the attacker's code runs in the contract's storage (overwrite owner, selfdestruct) | B.6.2 | B11_28, B62_01, B62_02, B62_03 | B: 10 pairs | yes | destination only: cannot speak to B.6.1 |
| slither | calls-loop | src | external call inside a loop | STRUCT | no | a reverting callee blocks the loop: denial of service, not gas, and not an unauthorized action | B.7 (call failure, not gas) | B7_02, B7_03 | D: B7_02; B: B61_02,B7_03 | yes | property is DoS by a failing callee; B.7 pairs use non-blocking payments, so only the loop construct matches |
| slither | costly-loop | src | state variable written inside a loop | STRUCT | only if | the collection can grow through unprivileged actions and the loop is in a privileged operation | B.7 | B7_01, B7_04 (storage writes over a growing array) | never | no | never fired, although B7_01 writes isMember[...] inside the loop; cause not verified |
| slither | uninitialized-state | src | state variable read but never written | GEN | only if | the variable is a one-time flag or an authorization variable whose default value lets callers in; an owner left at address(0) only locks everyone out | B.4.2 when the variable is a one-time flag; B.4.1 when it is the owner | B42_02 (flag never set) | D: B42_02 | no | E-able only where the uninitialized variable is the authorization or lifecycle variable |
| slither | shadowing-state | src | state variable redeclared in a derived contract (wiki scenario: shadowed owner breaks the base modifier) | GEN | no | the base modifier reads a never-assigned owner and rejects everyone: the owner is locked out, nobody unauthorized gets in | B.4.3 / B.1.2 (guard reads a never-assigned owner) | none | never | no | GAP: no shadowed-owner case; taxonomy placement to decide (inheritance vs misapplied guard) |
| slither | incorrect-modifier | src | modifier that can finish without executing _ or reverting (function returns defaults) | UNREL | n/a (not access control) |  | - | none | never | no | the restricted body is not executed: not an authorization failure |
| slither | unused-return | src | return value of an external call not used | GEN | only if | the ignored value is the authorization decision | B.1.2 (unenforced outcome) when the call is the authorization check | B12_05/B12_15/B12_37 use internal helpers or low-level calls: outside the trigger | B: B63_01 | no | fires on B63_01 both, unrelated |
| slither | multiple-constructors | src | both old-style and constructor-keyword constructors | UNREL | n/a (not access control) |  | - | none | never | no | compiler-level ambiguity, not B.4.4 (B.4.4 is a misnamed constructor, i.e. no constructor) |
| slither | reused-constructor | src | base constructor called twice in the hierarchy | GEN | no | happens at deployment, under the deployer's control | B.4.3 | none | never | no | initialization across inheritance; no benchmark case of this form |
| slither | gelato-unprotected-randomness | src | _requestRandomness reachable from an unprotected function | AUTH | only if | requesting randomness is a privileged action in the policy (timing a draw) | B.1.1 | none | never | no | protocol-specific; not a benchmark gap |
| slither | controlled-array-length | src | array length assigned from user input (arbitrary storage write, pre-0.6) | UNREL | n/a (not access control) |  | - (arbitrary storage write) | none | never | no | can overwrite owner, but the taxonomy has no arbitrary-write leaf |
| slither | events-access | src | owner-like state variable written without emitting an event | POLICY | no | only monitoring is affected | outside taxonomy (monitoring) | many | B: B12_04,B21_02 | no | fires on B12_04, B21_02 both |
| slither | missing-zero-check | src | address parameter stored or used without a != 0 check | POLICY | no | only an authorized caller can set the zero address; it harms itself | outside taxonomy (input validation; zero owner) | many | D: B32_04,B62_02,B63_01,B63_03; B: 44 pairs | no | fires on 50 cases, almost always on both versions |
| mythril | SWC-105 Unprotected Ether Withdrawal | src | an attacker transaction sequence ends with the attacker's balance increased (creator may transact first) | AUTH | yes | the reported transaction sequence is itself the exploit | B.1.1 / B.1.2 (ether), at the sink | all cases where an unauthorized caller can extract ether | D: 23 pairs; B: 29 pairs | yes | semantic: insensitive to how the guard fails, so it speaks to B.1.1 and B.1.2 equally |
| mythril | SWC-106 Unprotected Selfdestruct | src | SELFDESTRUCT reachable by an attacker transaction | AUTH | yes | the reported transaction sequence is itself the exploit | B.1.1 / B.1.2 (selfdestruct) | B11_27, B12_14, B12_26 | D: B11_27,B12_26; B: B12_14 | yes |  |
| mythril | SWC-112 Delegatecall to user-supplied address | src | DELEGATECALL target can equal the attacker with caller = attacker; calldata not analysed | AUTH (destination) | yes | the attacker chooses the code that runs in the contract's storage | B.6.2 | B62_01-03, B11_28, B12_27 | D: 7 pairs; B: B11_07,B12_09,B12_15,B32_03 | yes |  |
| mythril | SWC-115 Dependence on tx.origin | src | ORIGIN flows into a JUMPI condition | AUTH | only if | the branch is an authorization decision | B.2.1 | B21_01-05 | D: B21_01,B21_02,B21_04,B21_05 | yes |  |
| mythril | SWC-104 Unchecked return value | src | return value of a CALL not checked | GEN | only if | the unchecked call is the authorization check | B.1.2 (unenforced outcome) when the call is the authorization call | B12_15 (success flag of the authorization call ignored) | D: B12_15 | no | fired D on B12_15: E-able there |
| mythril | SWC-124 Write to arbitrary storage | src | SSTORE to an attacker-controlled slot | UNREL | n/a (not access control) |  | - (arbitrary storage write) | none | never | no |  |
| mythril | SWC-107 External call to user-supplied address | src | CALL to attacker-controllable address forwarding gas (reentrancy/gas warning) | UNREL | n/a (not access control) |  | - | many | B: 9 pairs | no | fires on B.6.3 pairs, but the property is reentrancy, not authority |
| mythril | SWC-113 Multiple calls in a single transaction | src | several external calls in one transaction (DoS if one fails) | STRUCT | no | denial of service when one call fails, not an unauthorized action | B.7 (call failure, not gas) | B7_02, B7_03 | D: B7_02; B: B12_15,B12_33,B5_04,B62_02,B63_03; S: B11_35 | no |  |
| aderyn | eth-send-unchecked-address | doc/out | ether sent to a parameter address with no msg.sender check on the path | AUTH (inferred) | only if | the ether sent is not owed to the caller | B.1.1 (ether) | B.1.1/B.1.2 cases sending ether to a parameter | D: 11 pairs; B: 26 pairs; S: B7_02 | yes | semantics inferred from outputs only; any msg.sender check seems to count |
| aderyn | arbitrary-transfer-from | doc/out | transferFrom with a parameter as from; require(from == msg.sender) recognised | AUTH | yes | anyone moves tokens of any user who approved the contract | B.1.1 (arbitrary from) | B11_11 | D: B11_11 | yes |  |
| aderyn | tx-origin-used-for-auth | doc/out | tx.origin in a check, modifiers included | AUTH | yes | the rule targets authorization uses; phishing through a contract the owner calls | B.2.1 | B21_01-05 | D: B21_01,B21_02,B21_03,B21_05,B22_01 | yes |  |
| aderyn | unprotected-initializer | doc/out | function named *init* without a guard; any require counts | AUTH (name-based) | only if | the routine writes privileged state (owner, roles); with no guard at all it is callable again at any time | B.4.1 / B.4.2 | B41_01-02, B42_01, B43_01-03, B61_01 library | D: B42_01,B43_03,B61_01 | yes | purpose-named routines (setup, configure) are outside the trigger, which matches the taxonomy's point |
| aderyn | delegate-call-unchecked-address | doc/out | delegatecall to a parameter address; a mapping whitelist is not recognised | STRUCT | yes | the attacker chooses the code that runs in the contract's storage | B.6.2 | B62_01-03, B11_28 | D: B11_15,B11_28; B: B12_15,B62_01,B62_02,B62_03 | yes |  |
| aderyn | ecrecover | doc | any direct ecrecover (malleability) | STRUCT | only if | the signature bytes, not the signed message, are used as the replay identifier | B.5 (malleability only) | B5_05 | B: B5_01,B5_02,B5_03,B5_04,B5_05,B5_06 | yes | fires on every ecrecover; E only on B5_05 |
| aderyn | unchecked-return | doc/out | return value of a call not used | GEN | only if | the ignored value is the authorization decision | B.1.2 (unenforced outcome) | B12_05 (helper result discarded) | D: B12_05; B: B11_10,B11_11,B62_02,B63_01,B63_03 | no | fired D on B12_05 and B on unrelated transfers |
| aderyn | costly-loop | doc | storage reads/writes inside a loop | STRUCT | only if | the collection can grow through unprivileged actions and the loop is in a privileged operation | B.7 | B7_01, B7_03, B7_04 | D: B7_01; B: B42_03,B7_03,B7_04 | no | cost, not unbounded growth |
| aderyn | require-revert-in-loop | doc | require/revert inside a loop | UNREL | n/a (not access control) |  | - (DoS by revert) | none | B: B61_02 | no | B.7 excludes generic reverts |
| aderyn | selfdestruct | doc | use of deprecated selfdestruct | STRUCT | no | presence of selfdestruct; whether it is protected is not assessed | B.1.1/B.1.2 (selfdestruct operation present) | B11_27, B12_14, B12_26 | B: B11_09,B11_27,B12_14,B12_26 | no | deprecation notice, no authorization reasoning |
| aderyn | state-variable-shadowing | doc | state variable shadowed in a derived contract | GEN | no | as Slither shadowing-state: the owner is locked out | B.4.3 / B.1.2 | none | never | no | same GAP as Slither shadowing-state |
| aderyn | abi-encode-packed-hash-collision | doc | abi.encodePacked with several dynamic arguments hashed | STRUCT | only if | the hash is a signed authorization and the colliding encoding authorizes a different action | B.5 (incomplete binding) | none | never | no | GAP: no B.5 case where two different authorizations hash to the same message |
| aderyn | function-selector-collision | doc | two functions with the same selector (proxy/implementation clash) | UNREL | n/a (not access control) |  | - | none | never | no |  |
| aderyn | centralization-risk | doc | functions restricted to an owner/role (privileged role exists) | POLICY | no | a correctly restricted privileged function | outside taxonomy (privilege concentration) | many | B: 20 pairs; S: B11_29 | no | fires on correct guards; must never count as evidence for a leaf |
| aderyn | state-no-address-check | doc | address state variable set without a zero/validity check | POLICY | no | only an authorized caller can set a bad address | outside taxonomy (input validation) | many | B: 37 pairs | no |  |
| semgrep | erc20-public-burn | src | public burn(address,uint) with no msg.sender use | AUTH (pattern) | yes | anyone burns other accounts' tokens | B.1.1 (burn) | B11_23 (B11_03 burnFrom is outside the pattern) | D: B11_23 | no | fired D on B11_23 |
| semgrep | unrestricted-transferownership | src | public transferOwnership(address) without modifier and without a msg.sender check | AUTH (pattern) | yes | anyone takes ownership | B.1.1 (ownership) | B11_17 | D: B11_17 | yes |  |
| semgrep | bad-transferfrom-access-control | src | transferFrom with a from parameter not checked against msg.sender | AUTH (pattern) | yes | anyone moves tokens of users who approved the contract | B.1.1 (arbitrary from) | B11_11 has a from parameter but no to parameter: outside the pattern | never | yes | manifestation differs |
| semgrep | erc721-arbitrary-transferfrom | src | custom ERC721 _transfer without ownership/approval check | AUTH (pattern) | yes | anyone moves other owners' NFTs | B.1.1 | none | never | no | no ERC721 case |
| semgrep | erc20-public-transfer | src | _transfer declared public | AUTH (pattern) | yes | anyone moves other accounts' tokens | B.3.2 | none | never | no | B.3.2 cases expose _mint/_transferOwnership/_setImplementation/_addMinter, not _transfer |
| semgrep | redacted-cartel-custom-approval-bug | src | transferFrom spends the allowance of the wrong pair | AUTH (pattern) | yes | the caller spends an allowance granted to someone else | B.1.2 (authorization source) | B12_11 (OZ _spendAllowance form, outside the pattern) | never | no | manifestation differs |
| semgrep | tecra-coin-burnfrom-bug | src | burn(from) checking _allowances[$S][$FROM] (indices swapped) | AUTH (pattern) | yes | the caller burns tokens using an allowance in the wrong direction | B.1.2 (authorization source) | B12_11 (OZ form, outside the pattern) | never | no | manifestation differs |
| semgrep | accessible-selfdestruct | src | selfdestruct with a parameter beneficiary in a function without guard | AUTH (pattern) | yes | anyone destroys the contract and chooses the beneficiary | B.1.1 (selfdestruct) | B11_27 puts selfdestruct in the internal helper _close: outside an intraprocedural pattern | never | yes | the operation-axis helpers hide the sink from single-function patterns |
| semgrep | delegatecall-to-arbitrary-address | src | parameter flows to delegatecall target; whitelists not modelled | STRUCT | yes | the attacker chooses the code that runs in the contract's storage | B.6.2 | B62_01-03, B11_28 | D: B11_15; B: B12_15,B62_01,B62_02,B62_03 | yes |  |
| semgrep | arbitrary-low-level-call | src | parameter flows to both target and calldata of call | STRUCT | only if | the contract holds authority worth abusing: token balances, users' approvals, roles in other contracts | B.6.3 | B63_01-03 | B: B63_01,B63_02,B63_03 | yes |  |
| semgrep | missing-assignment | src | expression statement with no effect (e.g. a == b;) | GEN | only if | the statement without effect is the authorization comparison | B.1.2 (unenforced outcome) | B12_04, B12_36 | D: B12_04,B12_36 | no | fired D on both |
| semgrep | thirdweb-vulnerability | src | file imports both ERC2771Context and Multicall (regex on imports) | STRUCT | only if | a trusted forwarder is configured and multicall delegatecalls user data without re-appending the sender (vulnerable OZ versions) | B.6.1 | B61_02 is self-contained (no imports): outside the trigger | never | no | manifestation differs: the rule needs library imports |
| semgrep | superfluid-ctx-injection | src | decodeCtx without isCtxValid | AUTH (pattern) | yes | a crafted context impersonates another account | B.6.1 / B.2-like identity spoofing | none | never | no | protocol-specific |
| semgrep | proxy-storage-collision | src | proxy contract declaring its own state variables | STRUCT | only if | the colliding slot holds authorization state and an unprivileged path writes it | B.6.1 (storage lent to the delegate) | none | never | no | GAP? storage collision overwriting the owner slot; relates to the storage-vs-identity observation on B.6 |
| semgrep | uniswap-callback-not-protected | src | uniswapV3SwapCallback-like callback without caller check | AUTH (pattern) | yes | anyone calls the callback and makes the contract pay | B.1.1 (callback) | B11_10 (flashCallback name, outside the pattern) | never | yes | manifestation differs |
| semgrep | uniswap-v4-callback-not-protected | src | v4 callback without onlyPoolManager | AUTH (pattern) | yes | anyone calls the callback and makes the contract pay | B.1.1 (callback) | none | never | no |  |
| semgrep | oracle-price-update-not-restricted | src | oracle setter without caller check | AUTH (pattern) | yes | anyone sets the price | B.1.1 (state write) | none | never | no | protocol-specific |
| semgrep | sense-missing-oracle-access-control | src | oracle update not restricted | AUTH (pattern) | yes | anyone updates the oracle | B.1.1 | none | never | no | protocol-specific |
| semgrep | compound-sweeptoken-not-restricted | src | sweepToken callable by anyone | AUTH (pattern) | yes | anyone sweeps tokens (in Compound, the underlying) | B.1.1 | none | never | no | protocol-specific |
| semgrep | rigoblock-missing-access-control | src | setMultipleAllowances without onlyOwner | AUTH (pattern) | yes | anyone sets allowances on the pool's tokens | B.1.1 | none | never | no | protocol-specific |
| semgrep | public-transfer-fees-supporting-tax-tokens | src | public _transferFeesSupportingTaxTokens without modifiers | AUTH (pattern) | yes | anyone moves tokens through the internal routine | B.3.2 | none | never | no | protocol-specific |
| semgrep | openzeppelin-ecdsa-recover-malleable | src | OZ ECDSA.recover with a vulnerable OZ version | STRUCT | only if | the signature bytes are used as the replay identifier | B.5 (malleability) | B5_05 uses raw ecrecover: outside the trigger | never | no |  |
| semgrep | encode-packed-collision | src | abi.encodePacked with variable-length arguments | STRUCT | only if | the hash is a signed authorization and the colliding encoding authorizes a different action | B.5 (incomplete binding) | none | never | no | same GAP as Aderyn abi-encode-packed-hash-collision |
| semgrep | msg-value-multicall | src | msg.value reused across multicall | UNREL | n/a (not access control) |  | - | none | never | no | removed B61_03 had this form: not access control |
| semgrep | use-ownable2step | src | contract inherits Ownable instead of Ownable2Step | POLICY | no | a one-step transfer is done by the owner itself | outside taxonomy (one-step ownership transfer) | many | B: B11_02,B11_07,B11_12,B11_13,B11_14,B11_30 | no |  |
| solhint | avoid-tx-origin | src | any tx.origin | STRUCT | only if | tx.origin authorizes (B.2.1) or attributes an action (B.2.2) | B.2.1 / B.2.2 | B21_*, B22_* | D: 8 pairs | yes |  |
| solhint | func-visibility | src | function without visibility keyword | STRUCT | only if | Solidity < 0.5 and the function was meant to be internal and performs a privileged operation | B.3.2 | B32_04 (0.4.24) | D: B32_04; B: 111 pairs; S: B41_01,B41_02,B41_03 | yes | only meaningful for Solidity < 0.5 |
| solhint | state-visibility | src | state variable without visibility keyword | STRUCT | no | the default is internal | B.3.1 (default visibility) | none | never | yes | B.3.1 cases declare visibility explicitly |
| solhint | constructor-syntax | src | old-style constructor (function named as the contract) | STRUCT | no | a correctly named old-style constructor is a constructor; the B.4.4 defect is when the name does not match, which this rule does not see | B.4.4 | B44_01-03 (0.4.24): the misnamed function is not recognised as a constructor, so the vul files are outside the trigger | never | no | structurally blind to B.4.4: it needs the name to match |
| solhint | no-complex-fallback | src | fallback with more than a few statements | UNREL | n/a (not access control) |  | - | B61_01 proxy, upgrade cases | B: B11_07,B11_24,B12_09,B12_23,B32_03 | no |  |
| solhint | avoid-low-level-calls | src | any call/delegatecall | STRUCT | no | presence of a low-level call | B.6.x construct | B6x, B11_28 ... | B: 15 pairs | no | fires on both versions everywhere |
| smartcheck | SOLIDITY_TX_ORIGIN | src | tx.origin not compared with msg.sender | STRUCT | only if | tx.origin authorizes or attributes an action | B.2.1 / B.2.2 | B21_*, B22_* | D: B21_02,B21_03,B21_05,B22_01,B22_02,B22_03 | yes |  |
| smartcheck | SOLIDITY_VISIBILITY | src | function without visibility keyword | STRUCT | only if | Solidity < 0.5 and the function was meant to be internal and performs a privileged operation | B.3.2 | B32_04 | D: B32_04; B: 115 pairs; S: B41_03 | yes | 0.8 parse artefacts on constructors/receive |
| smartcheck | SOLIDITY_PRIVATE_MODIFIER_DONT_HIDE_DATA | src | any private state variable | STRUCT | no | a readable private value is a confidentiality issue; it is exploitable only if the value is a secret that authorizes something, which is the case we excluded from B.3.1 | B.3.1 (confidentiality view) | B31_01-02 (excluded pairs) | D: B41_01; B: B31_01,B31_02,B31_03,B31_04; S: B42_01,B42_03,B42_04,B7_01 | yes | the retained B.3.1 pairs (B31_03-04) concern public state read on-chain: outside the trigger |
| smartcheck | SOLIDITY_GAS_LIMIT_IN_LOOPS | src | for loop bounded by .length | STRUCT | only if | the collection can grow through unprivileged actions and the loop is in a privileged operation | B.7 | B7_01-04 | D: B7_01,B7_03,B7_04; B: B42_03,B61_02 | yes |  |
| smartcheck | SOLIDITY_TRANSFER_IN_LOOP | src | transfer() inside a loop | STRUCT | no | a reverting recipient blocks the loop: denial of service, not gas | B.7 (call failure) | none (B7_02/03 use call) | never | yes |  |
| smartcheck | SOLIDITY_EXTRA_GAS_IN_LOOPS | src | state read/.length in loop condition (gas optimisation) | UNREL | n/a (not access control) |  | - | B7_* | D: B7_01,B7_03,B7_04; B: B42_03,B61_02 | no | optimisation advice |
| smartcheck | SOLIDITY_UNCHECKED_CALL | src | low-level call result unused | GEN | only if | the unchecked call is the authorization check | B.1.2 (unenforced outcome) | B12_15 uses staticcall, outside the pattern | B: 7 pairs | no | fires on both versions of unrelated cases |
| smartcheck | SOLIDITY_OVERPOWERED_ROLE | src | owner-only function with parameters (privileged role) | POLICY | no | a correctly restricted privileged function | outside taxonomy (privilege concentration) | many | B: B12_01,B12_04,B21_02,B62_02,B63_01; S: B11_01,B11_04 | no |  |
| smartcheck | SOLIDITY_ARRAY_LENGTH_MANIPULATION | src | assignment to .length | UNREL | n/a (not access control) |  | - (arbitrary storage write) | none | never | no |  |
| wake | unprotected-selfdestruct | src | selfdestruct publicly executable under Wake's ownership model (polarity-, \|\|/&&- and helper-aware) | AUTH | yes | anyone destroys the contract | B.1.1 / B.1.2 (selfdestruct) | B11_27, B12_14, B12_26 | D: B11_27,B12_26; B: B12_14 | yes |  |
| wake | tx-origin | src | any tx.origin, special cases for comparisons | STRUCT | only if | tx.origin authorizes or attributes an action | B.2.1 / B.2.2 | B21_*, B22_* | D: 8 pairs | yes |  |
| wake | unsafe-delegatecall | src | delegatecall destination not provably safe, statement publicly executable | STRUCT | only if | the destination can be influenced by an unprivileged caller (Wake also flags destinations set by the owner) | B.6.2 | B62_01-03, B11_28 | D: B11_24,B11_28,B12_09,B12_23,B12_27,B32_03; B: B12_15,B62_01,B62_02,B62_03 | yes |  |
| wake | unchecked-return-value | src | return value of a function call not used | GEN | only if | the ignored value is the authorization decision | B.1.2 (unenforced outcome) | B12_05 | D: B12_05; B: B11_10,B11_11,B62_02,B63_01,B63_03 | no | fired D on B12_05 |
| wake | unused-modifier | src | modifier defined but never applied | GEN | only if | a function that should apply the modifier performs a privileged operation without it (that is B.1.1 itself) | B.1.1 (guard defined, not applied) | B11_29 | D: B11_29 | no | fired D on B11_29; the listing in the taxonomy (B.1.1) is exactly this form |
| achecker | violated-ac-check | src | AC items = storage read in a JUMPI with CALLER; a path writes an AC item without the check | AUTH (identity state) | yes | the attacker writes the authorization variable, then passes the check | B.1.1 / B.4.x on owner-like variables | B11_17, B41_*, B42_*, B43_*, B44_* | D: 10 pairs; B: 7 pairs | yes |  |
| achecker | violated-ac-item-change | src | AC item written by a function that bypasses the check | AUTH | yes | the attacker writes the authorization variable | B.1.1 / B.4.x | as above | D: 10 pairs; B: 7 pairs | yes |  |
| achecker | missing-ac-check | src | CALL/DELEGATECALL/SELFDESTRUCT with attacker-controlled critical argument and no check | AUTH | yes | the attacker reaches the call/selfdestruct with a chosen critical argument | B.1.1 / B.6.2 | B11_27, B11_28, B11_05, B62_* | D: 7 pairs; B: B62_01,B62_03 | yes |  |
| somo | bypassable-modifier | src | an unprotected entry point writes state that a modifier reads | AUTH (modifier guards) | yes | the attacker writes the state the modifier reads, then passes it | B.1.1 / B.4.x / B.1.2 (authorization source) | B43_01 | D: B43_01 | yes |  |
| mando | access_control | doc | contract-level class label | LABEL | n/a (not access control) |  | none | - | S: B44_03 | yes |  |
| mando | denial_of_service | doc | contract-level class label | LABEL | n/a (not access control) |  | none | - | S: B44_03 | yes |  |
| ccc | No whitelisting of calls proxied to another contract | doc | delegatecall/forward without destination whitelist | STRUCT | only if | the forwarded-to code contains a function that grants authority (B61_01: the library's initializer) | B.6.1 / B.6.2 | B61_01 proxy, B62_* | never | no | alias bug: never matched by the scoring |
| ccc | Non constructor function insufficiently restricts writes to to access control variables | doc | AC variable written outside the constructor without restriction | AUTH | yes | the attacker writes the authorization variable | B.1.1 / B.4.x | B11_17, B41_*, B42_* | B: B41_02,B61_01 | no | alias bug |
| ccc | Operation may lead to a denial of essential contract function. | doc | denial of service of an essential function | STRUCT | only if | the cause is gas and the blocked function is privileged | B.7 (if gas) | B7_* | B: B7_03 | no | alias bug; must not be E without the gas cause |
