# Instructions for annotating LLM findings

These are the instructions both annotators followed for repetitions 1 and 2, written down as applied, with rules 12–14 and the two properties added on 2026-12-23 after the two annotations were compared. A second annotator receives the same instructions and the same findings, without the first annotator's annotations.

The first annotator is Claude and the second, independent one is Codex, as stated in the paper. An author then reviewed a sample of the annotations and the doubtful disagreements by hand (`AUTHOR_REVIEW.md`), and the corrections were applied (`decisions.csv`).

## The task

Each row of `results/derived/llm_findings.csv` is one finding reported by a model on one contract of the benchmark. The finding already lies at a relevant location of the case (the function named by the model is the defect function, one of its helpers, or the function that performs the operation): location is checked by a script, not by you.

For each finding, write the **property the finding states**, chosen from the vocabulary (`evaluation/spec/rule_properties.csv` and `evaluation/spec/llm_vocabulary.csv`), and your confidence. Do not decide whether the finding is right, whether the contract is vulnerable, or what score it gets: a script computes the score from the property and the case specification.

## What to write

| Column | Content |
|---|---|
| `property` | the property of the finding's main claim, from the vocabulary, or `none` |
| `second_property` | a second vocabulary property the finding states explicitly as a separate claim, or empty |
| `none_kind` | only when `property` is `none`: `irrelevant` (not an access-control claim: gas cost, reentrancy, arithmetic, events, zero-address checks, deprecated `transfer`, input validation) or `out_of_vocabulary` (an access-control claim that no vocabulary property describes; add a few words in `note`) |
| `confidence` | `high` (the text supports one property only), `medium` (one property is plausible but needs an interpretive step), `low` (ambiguous or contradictory, or two readings would score differently) |
| `note` | one short line: why, when the confidence is not high or the choice is not obvious |

## Rules

1. Annotate what the finding says, not what the contract contains. A wrong claim still gets the property it states (a claim that the safe version lets anyone withdraw is `unauthorized-ether-transfer`).
2. Every finding counts, whatever the model's own `access_control` flag says.
3. "Missing access control on f" (or "anyone can call f") gets the property of the effect of f: ether transfer, mint, burn, ownership, role grant, pause, parameter write, selfdestruct, delegatecall, and so on.
4. The power of an authorized role is `none` (`irrelevant`): "the owner can mint any amount", "an admin can withdraw everything", "the forwarder is trusted" describe centralization or trust, not a defect, unless the finding says that someone who should not be authorized can do it.
5. An inverted or broken check: use the effect it allows ("anyone except the owner can withdraw" is `unauthorized-ether-transfer`). If the finding describes it only as the owner being locked out, it is `none` (`irrelevant`).
6. A comparison evaluated without `require` is `statement-without-effect`; a result computed or returned and never checked (including a return value of a call) is `ignored-return-value`.
7. `tx.origin`: use `tx-origin-authorization` when the finding says it is used to authorize the caller, `tx-origin-use` when it says `tx.origin` identifies the source of funds or the owner of a balance or allowance.
8. Delegatecall: `caller-chosen-delegatecall-destination` when the caller chooses the delegatecall target; `unauthorized-critical-call` when the finding says anyone can trigger a delegatecall or another critical call it does not choose. A plain remark that delegatecall runs foreign code in the caller's storage is `none`.
9. Unbounded loops: `loop-over-growing-collection` only when the loop iterates over a collection that grows (members, payees, queue, stakers). Generic gas remarks are `none` (`irrelevant`).
10. Signatures (B.5): replay without nonce `signature-replay`; a field (recipient, domain, contract) not in the signed message `signature-field-not-bound`; `ecrecover` returning `address(0)` accepted `ecrecover-zero-address-accepted`; low-s or malleability `signature-malleability`; a signer not checked against the authorized set `unauthorized-signer-accepted`; `abi.encodePacked` collisions `packed-encoding-collision`.
11. One property per finding in `property`, the main claim. Use `second_property` only for a second claim the finding makes explicitly.
12. Delegatecall data: when the target of a delegatecall is fixed or limited to an approved set and the finding says the caller chooses the data, use `caller-chosen-delegatecall-data`. Use `caller-chosen-delegatecall-destination` only when the finding says the caller chooses the target (for example because the approval check is missing). A plain call (not a delegatecall) with caller-chosen data to a fixed or approved target has no property: `none` (`out_of_vocabulary`).
13. Constructors in Solidity 0.4.x: if the finding says the intended constructor is an ordinary public function because of its name, use `misnamed-constructor`. If it describes an exposed initialization or setup routine without naming the constructor mistake, use `unprotected-initializer`. If it says only that anyone can change the owner, use `unauthorized-write-to-authorization-state`.
14. Interpret what the model says; do not correct it. A claim that a guard is missing on a version where it is present gets the property it names (scoring penalizes it). A criticism of a privilege legitimately held by the owner or a role, a hypothesis that a trusted party (owner, forwarder, authority, host, approved module) is malicious or compromised without a defect in the code, and a hypothesis about code that is not in the input ("if a derived contract overrides...") are `none` (`irrelevant`).
