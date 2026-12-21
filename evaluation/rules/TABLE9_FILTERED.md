# Table 9, filtered (internal)

Kept: rules whose flagged condition can, on its own, make a contract exploitable. "yes": the
flagged condition is the vulnerability. "only if": exploitable when ordinary context holds
(the contract holds funds, users approved it, the ignored value is the authorization decision...),
so the flagged code is still the only defect. Dropped: rules whose flagged condition is never an
access-control exploit on its own, rules that need a second defect or protocol logic outside the
flagged code, and rules not exploitable on the EVM version the benchmark labels hold for (Prague).

Kept: 61 rules (30 yes, 31 only if).

| Tool | Rule | Exploitable alone | Condition | Leaf | Cases in trigger | New pair |
|---|---|---|---|---|---|---|
| slither | arbitrary-send-eth | only if | the ether sent is not owed to the caller (a withdraw(to) of the caller's own balance is safe and partly exempted by the rule) | B.1.1 (ether) | B.1.1/B.1.2 cases that send ether to a parameter |  |
| slither | suicidal | yes | anyone calls the function and destroys the contract | B.1.1 (selfdestruct) | B11_27 (+ B12_14, B12_26 for B.1.2) |  |
| slither | arbitrary-send-erc20 | yes | anyone moves tokens of any user who approved the contract (approval is the contract's normal use) | B.1.1 (arbitrary from) | B11_11 |  |
| slither | arbitrary-send-erc20-permit | only if | a victim's permit signature or allowance can be used by someone else and the tokens reach a caller-chosen destination | B.1.1 / B.5 | none | B11_39 |
| slither | protected-vars | yes | the annotation states the policy; a write without the named protection violates it | B.1.1 | none (needs source annotations) |  |
| slither | tx-origin | only if | the condition is an authorization check (then phishing through a contract the owner calls); tx.origin in a non-authorization condition is not exploitable | B.2.1 | B21_01, B21_03, B21_05 (B21_02 modifier, B21_04 mixed are outside the trigger) |  |
| slither | controlled-delegatecall | yes | the attacker's code runs in the contract's storage (overwrite owner, selfdestruct) | B.6.2 | B11_28, B62_01, B62_02, B62_03 |  |
| slither | costly-loop | only if | the collection can grow through unprivileged actions and the loop is in a privileged operation | B.7 | B7_01, B7_04 (storage writes over a growing array) | B7_05 |
| slither | uninitialized-state | only if | the variable is a one-time flag or an authorization variable whose default value lets callers in; an owner left at address(0) only locks everyone out | B.4.2 when the variable is a one-time flag; B.4.1 when it is the owner | B42_02 (flag never set) |  |
| slither | unused-return | only if | the ignored value is the authorization decision | B.1.2 (unenforced outcome) when the call is the authorization check | B12_05/B12_15/B12_37 use internal helpers or low-level calls: outside the trigger | B12_40 |
| mythril | SWC-105 Unprotected Ether Withdrawal | yes | the reported transaction sequence is itself the exploit | B.1.1 / B.1.2 (ether), at the sink | all cases where an unauthorized caller can extract ether |  |
| mythril | SWC-106 Unprotected Selfdestruct | yes | the reported transaction sequence is itself the exploit | B.1.1 / B.1.2 (selfdestruct) | B11_27, B12_14, B12_26 |  |
| mythril | SWC-112 Delegatecall to user-supplied address | yes | the attacker chooses the code that runs in the contract's storage | B.6.2 | B62_01-03, B11_28, B12_27 |  |
| mythril | SWC-115 Dependence on tx.origin | only if | the branch is an authorization decision | B.2.1 | B21_01-05 |  |
| mythril | SWC-104 Unchecked return value | only if | the unchecked call is the authorization check | B.1.2 (unenforced outcome) when the call is the authorization call | B12_15 (success flag of the authorization call ignored) |  |
| aderyn | eth-send-unchecked-address | only if | the ether sent is not owed to the caller | B.1.1 (ether) | B.1.1/B.1.2 cases sending ether to a parameter |  |
| aderyn | arbitrary-transfer-from | yes | anyone moves tokens of any user who approved the contract | B.1.1 (arbitrary from) | B11_11 |  |
| aderyn | tx-origin-used-for-auth | yes | the rule targets authorization uses; phishing through a contract the owner calls | B.2.1 | B21_01-05 |  |
| aderyn | unprotected-initializer | only if | the routine writes privileged state (owner, roles); with no guard at all it is callable again at any time | B.4.1 / B.4.2 | B41_01-02, B42_01, B43_01-03, B61_01 library |  |
| aderyn | delegate-call-unchecked-address | yes | the attacker chooses the code that runs in the contract's storage | B.6.2 | B62_01-03, B11_28 |  |
| aderyn | unchecked-return | only if | the ignored value is the authorization decision | B.1.2 (unenforced outcome) | B12_05 (helper result discarded) |  |
| aderyn | costly-loop | only if | the collection can grow through unprivileged actions and the loop is in a privileged operation | B.7 | B7_01, B7_03, B7_04 |  |
| aderyn | abi-encode-packed-hash-collision | only if | the hash is a signed authorization and the colliding encoding authorizes a different action | B.5 (incomplete binding) | none | B5_07 |
| semgrep | erc20-public-burn | yes | anyone burns other accounts' tokens | B.1.1 (burn) | B11_23 (B11_03 burnFrom is outside the pattern) |  |
| semgrep | unrestricted-transferownership | yes | anyone takes ownership | B.1.1 (ownership) | B11_17 |  |
| semgrep | bad-transferfrom-access-control | yes | anyone moves tokens of users who approved the contract | B.1.1 (arbitrary from) | B11_11 has a from parameter but no to parameter: outside the pattern | B11_40 |
| semgrep | erc721-arbitrary-transferfrom | yes | anyone moves other owners' NFTs | B.1.1 | none | B11_41 |
| semgrep | erc20-public-transfer | yes | anyone moves other accounts' tokens | B.3.2 | none | B32_06 |
| semgrep | redacted-cartel-custom-approval-bug | yes | the caller spends an allowance granted to someone else | B.1.2 (authorization source) | B12_11 (OZ _spendAllowance form, outside the pattern) | B12_42 |
| semgrep | tecra-coin-burnfrom-bug | yes | the caller burns tokens using an allowance in the wrong direction | B.1.2 (authorization source) | B12_11 (OZ form, outside the pattern) | B12_43 |
| semgrep | accessible-selfdestruct | yes | anyone destroys the contract and chooses the beneficiary | B.1.1 (selfdestruct) | B11_27 puts selfdestruct in the internal helper _close: outside an intraprocedural pattern | B11_42 |
| semgrep | delegatecall-to-arbitrary-address | yes | the attacker chooses the code that runs in the contract's storage | B.6.2 | B62_01-03, B11_28 |  |
| semgrep | arbitrary-low-level-call | only if | the contract holds authority worth abusing: token balances, users' approvals, roles in other contracts | B.6.3 | B63_01-03 |  |
| semgrep | missing-assignment | only if | the statement without effect is the authorization comparison | B.1.2 (unenforced outcome) | B12_04, B12_36 |  |
| semgrep | superfluid-ctx-injection | only if | the sender decoded from the unvalidated context is used to authorize | B.6.1 / B.2-like identity spoofing | none | B12_44 |
| semgrep | proxy-storage-collision | only if | the colliding slot holds authorization state and an unprivileged path writes it | B.6.1 (storage lent to the delegate) | none | B42_05 |
| semgrep | uniswap-callback-not-protected | yes | anyone calls the callback and makes the contract pay | B.1.1 (callback) | B11_10 (flashCallback name, outside the pattern) | B11_43 |
| semgrep | uniswap-v4-callback-not-protected | only if | the hook body moves funds or writes state that the policy reserves to the pool manager | B.1.1 (callback) | none | B11_44 |
| semgrep | oracle-price-update-not-restricted | yes | anyone sets the price | B.1.1 (state write) | none | B11_45 |
| semgrep | sense-missing-oracle-access-control | yes | anyone updates the oracle | B.1.1 | none | B11_46 |
| semgrep | compound-sweeptoken-not-restricted | only if | the swept tokens go to a caller-chosen address; to a fixed admin, a call by anyone moves them where they were meant to go | B.1.1 | none | B11_47 |
| semgrep | rigoblock-missing-access-control | yes | anyone sets allowances on the pool's tokens | B.1.1 | none | B11_48 |
| semgrep | public-transfer-fees-supporting-tax-tokens | yes | anyone moves tokens through the internal routine | B.3.2 | none | B32_07 |
| semgrep | encode-packed-collision | only if | the hash is a signed authorization and the colliding encoding authorizes a different action | B.5 (incomplete binding) | none | B5_07 |
| solhint | avoid-tx-origin | only if | tx.origin authorizes (B.2.1) or attributes an action (B.2.2) | B.2.1 / B.2.2 | B21_*, B22_* |  |
| solhint | func-visibility | only if | Solidity < 0.5 and the function was meant to be internal and performs a privileged operation | B.3.2 | B32_04 (0.4.24) |  |
| smartcheck | SOLIDITY_TX_ORIGIN | only if | tx.origin authorizes or attributes an action | B.2.1 / B.2.2 | B21_*, B22_* |  |
| smartcheck | SOLIDITY_VISIBILITY | only if | Solidity < 0.5 and the function was meant to be internal and performs a privileged operation | B.3.2 | B32_04 |  |
| smartcheck | SOLIDITY_GAS_LIMIT_IN_LOOPS | only if | the collection can grow through unprivileged actions and the loop is in a privileged operation | B.7 | B7_01-04 |  |
| smartcheck | SOLIDITY_UNCHECKED_CALL | only if | the unchecked call is the authorization check | B.1.2 (unenforced outcome) | B12_15 uses staticcall, outside the pattern | B12_41 |
| wake | unprotected-selfdestruct | yes | anyone destroys the contract | B.1.1 / B.1.2 (selfdestruct) | B11_27, B12_14, B12_26 |  |
| wake | tx-origin | only if | tx.origin authorizes or attributes an action | B.2.1 / B.2.2 | B21_*, B22_* |  |
| wake | unsafe-delegatecall | only if | the destination can be influenced by an unprivileged caller (Wake also flags destinations set by the owner) | B.6.2 | B62_01-03, B11_28 |  |
| wake | unchecked-return-value | only if | the ignored value is the authorization decision | B.1.2 (unenforced outcome) | B12_05 |  |
| wake | unused-modifier | only if | a function that should apply the modifier performs a privileged operation without it (that is B.1.1 itself) | B.1.1 (guard defined, not applied) | B11_29 |  |
| achecker | violated-ac-check | yes | the attacker writes the authorization variable, then passes the check | B.1.1 / B.4.x on owner-like variables | B11_17, B41_*, B42_*, B43_*, B44_* |  |
| achecker | violated-ac-item-change | yes | the attacker writes the authorization variable | B.1.1 / B.4.x | as above |  |
| achecker | missing-ac-check | yes | the attacker reaches the call/selfdestruct with a chosen critical argument | B.1.1 / B.6.2 | B11_27, B11_28, B11_05, B62_* |  |
| somo | bypassable-modifier | yes | the attacker writes the state the modifier reads, then passes it | B.1.1 / B.4.x / B.1.2 (authorization source) | B43_01 |  |
| ccc | Non constructor function insufficiently restricts writes to to access control variables | yes | the attacker writes the authorization variable | B.1.1 / B.4.x | B11_17, B41_*, B42_* |  |
| ccc | Operation may lead to a denial of essential contract function. | only if | the cause is gas and the blocked function is privileged | B.7 (if gas) | B7_* |  |

## Dropped

- aderyn `ecrecover`: the defect is choosing the signature bytes as replay key; ecrecover itself is not the defect (the B5_05 fix keeps it)
- semgrep `openzeppelin-ecdsa-recover-malleable`: same as Aderyn ecrecover
- semgrep `thirdweb-vulnerability`: flags two imports; the defect is in the library versions, not in the flagged code
- ccc `No whitelisting of calls proxied to another contract`: exploitable only with a second defect in the forwarded-to code (compositional case)
- slither `unprotected-upgrade`: not exploitable at Prague: since EIP-6780 a selfdestruct reached through the logic contract no longer removes its code, so the proxies keep working (our labels hold at Prague)
- slither `gelato-unprotected-randomness`: harm depends on game logic beyond the flagged call (re-rolling a draw)
- slither `calls-loop`; slither `shadowing-state`; slither `reused-constructor`; slither `events-access`; slither `missing-zero-check`; mythril `SWC-113 Multiple calls in a single transaction`; aderyn `selfdestruct`; aderyn `state-variable-shadowing`; aderyn `centralization-risk`; aderyn `state-no-address-check`; semgrep `use-ownable2step`; solhint `state-visibility`; solhint `constructor-syntax`; solhint `avoid-low-level-calls`; smartcheck `SOLIDITY_PRIVATE_MODIFIER_DONT_HIDE_DATA`; smartcheck `SOLIDITY_TRANSFER_IN_LOOP`; smartcheck `SOLIDITY_OVERPOWERED_ROLE`: never an access-control exploit on their own (see the extended table).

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

