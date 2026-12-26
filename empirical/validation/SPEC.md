# Operational definitions of the AST analyzer (reference D of the blind validation)

Written by the annotator from the code, not from the reports.

- Analyzer: `AC_journal/experiments/ac_ast.py`, SHA-256 `2be05b7a72a557bae1a62d761a5182f919bc46051b1eba0e34f1259b8300b8c5`. This equals the `script` hash recorded in the run configuration of study `a8827e47de2976839549f8a5b9cb1b22130bebfff38928bfca9e5265013f416f` (status `complete`).
- Corpus: Zellic smart-contract-fiesta, revision `ec612458a66d1228180cb2c8a3dc923fb546e0c7`.
- Function and line references are to that file. Points that the code left open were put to the analyzer's author. Its answers and corrections, received on 2026-12-19, are incorporated here and recorded there. This version is frozen as reference D.

## 1. Unit of analysis

| Mode | When | What the analyzer sees |
|---|---|---|
| **typed unit** | The file lies under `.../extracted_contracts/`, its archived compilation unit (`contract.json`, sources and settings) compiles with the original compiler version, the file has a unique matching source key with identical bytes, and a record is actually produced (`direct_job`, `compile_archived_unit`). | The compiler AST of every source in the unit. Declarations, inheritance and calls can cross files of the unit. Only the manifest files are inventoried (`selected`). |
| **file fallback** | Any other case. | The AST of the single file, from the first installed compiler that accepts it (`parse`). The original version comes first if installed. The other candidates are the union of exact releases mentioned in the pragma and of the latest installed patch of each major/minor line, ordered with the pragma's lines first and then by decreasing version. Imports are not available, so bases, modifiers and functions defined elsewhere are missing. |

## 2. Conditions and candidate guards

A **condition** is the first argument of `require` or `assert`, the condition of an `if`, or the condition of a ternary (`analyze`).

A condition is a **candidate guard** (`unit_observations`, `guards`) only if:
- it is a `require` or `if` condition (`assert` and ternary are never guards), and
- it contains **anywhere** at least one of:
  - `msg.sender`;
  - `tx.origin`;
  - a call named `_msgSender`;
  - a local alias of `msg.sender`, that is an address local initialized with `msg.sender` and never reassigned, outside inline assembly (`local_sender_uses`);
  - a call named `hasRole`.

`msg.sig` alone does not qualify.

**A candidate guard is not necessarily an authorization check.** For example `require(balances[msg.sender] >= amount)` and `require(msg.sender != address(0))` are candidates.

**Predicate helpers.** A `require`/`if` condition that contains no caller form is still a candidate if it calls a resolved function without modifiers whose body is a single `return <expr>`, possibly along a chain of such helpers, and `<expr>` contains a caller form or `hasRole` (`predicate_origin`). An example is `require(isAdmin())`, where `isAdmin` returns `msg.sender == admin`.

## 3. When a candidate guard applies (`guard_statement`, `direct_guard_condition`)

A statement **applies** a guard only in these forms:

1. **`require(cond);` as a statement**, with `cond` a candidate. The rest of the block continues with the guard applied.
2. **`if (cond) { revert... } [else ...]`** where exactly one branch is a single revert: a `revert` statement or a call to `revert(...)`, alone in its block. The other branch continues with the guard applied. `if (cond) { emit E(); revert(); }` does not qualify: the branch has two statements.
3. **A call statement `f(...);`** to a resolved helper with no modifiers and a single statement that itself applies a guard by rules 1–3. An example is `_checkOwner();` whose body is `require(owner() == _msgSender())`. This rule is separate from the normal-exit summary of §4, which also covers helpers with several statements or with modifiers, for example `_authorizeUpgrade();`.
4. **Inside a modifier, an `if (cond)` candidate** with the placeholder `_` in exactly one branch. The guard applies on the branch that contains the placeholder.

The guard contributes **evidence tags** (`guard_bits`), computed on the condition. When the condition became a candidate through a predicate-helper chain and the compiler reference recovers the helper's body, the tags are computed on the helper's returned expression instead. The comparison node is classified before its operands, so `msg.sender != address(0)` gives ZERO only, not also OTHER.

- **ZERO:** the caller is compared with the zero address;
- **ORIGIN:** `tx.origin` is compared with `msg.sender` (or `_msgSender()` or an alias);
- **OTHER:** any other caller form or `hasRole`. If no other tag applies, the default is OTHER.

## 4. The walk through a function (`visit`)

The walk carries a **set of masks**. Each mask is the set of tags accumulated along one alternative path. A function starts with `{0}`, meaning no evidence.

- **Statements run in order.** An operation or call inside a statement sees the masks that entered the statement, so it receives no evidence from a guard in the same statement. It can still be G through an earlier guard.
- **`if`:** both branches are visited and their exits are joined by set union. Short-circuit evaluation is not modelled.
- **Loops (`for`, `while`, `do-while`):** zero or one iteration. `do-while` runs the body at least once, also with a literal `false` condition. A literal `true` condition has no zero-iteration exit, and a literal `false` condition skips the body of `for`/`while`. `break` goes to the loop exit. `continue` carries its states to the update expression and the condition within the bound, without a second visit of the body. In a legacy `do-while`, a `continue` that would need a second visit is flagged (`legacy_do_while_continue_beyond_bound`) and dropped.
- **`try`:** every clause block is visited.
- **Ending a path:** `return` ends the path and resumes the enclosing modifier after `_`. `revert`, `throw` and a call to `revert(...)` end the path with no exit.
- **Modifiers** wrap the body in invocation order (`visit_callable`). The modifier body is walked, `_` resumes the next layer, and invocation arguments are inspected with the current masks. Recorded as frontiers:
  - an unresolved modifier (`unresolved_modifier`): skipped;
  - a resolved modifier with more than one `_` (`multiple_modifier_placeholders`): still visited;
  - a base-constructor specifier (`base_constructor_edge`): skipped as a modifier layer.
- **A call used as a whole statement** (`f();`) to a resolved function with a body continues with the callee's **normal-exit masks** combined with the incoming ones. These summaries are computed first, as a least fixed point over all functions, and may come from bodies with several statements or with modifiers. Calls nested inside expressions (`x = f()`, `require(f())`) are followed in the graph, but their summaries are not imported into the rest of the calling statement. A `require(f())` can still add its own evidence if its condition is a candidate directly or through the predicate-helper rule.

## 5. Call graph (`resolve_internal_call`, `inspect`)

Followed edges:
- internal calls by name (with C3 linearization, either the compiler's own or recomputed on the unit);
- `private` calls;
- `super.f()`;
- explicit `Base.f()`;
- calls to library functions whose declaration and body are in the unit, including `using for`.

Each edge carries the masks of the calling statement.

Not followed:
- external calls to other contracts;
- calls through a variable receiver;
- code reached through `delegatecall`;
- free functions outside contracts.

Recorded as a **frontier** instead:
- `this.f()` (`self_external_dispatch`);
- missing or ambiguous targets (`ambiguous_or_missing_target`);
- abstract targets (`abstract_target`);
- incomplete inheritance (`incomplete_inheritance`).

Overloads are resolved by name and arity. When several candidates remain, they must share one recognizable signature. Argument types are not inferred to choose between different signatures.

## 6. Entry points (`runtime_entries`, roots in `unit_observations`)

**Runtime roots,** for each contract with `contractKind == contract` that is not abstract (`abstract` or `fullyImplemented == false`):
- every `public`/`external` function with a body in the linearized lineage, excluding constructors;
- `fallback` and `receive`, and the legacy unnamed fallback.

The key is the selector when available, otherwise the name and reconstructed signature, otherwise the name and declaration ID (in which case override deduplication is not guaranteed). Starting from the analysed contract and following the linearization, the first `public`/`external` declaration for a key is marked as seen before its body is checked. If it has no body, the analyzer does not fall back to a base body with the same key. Libraries and interfaces have no roots; library functions are traversed when called. Abstract contracts have no runtime roots. With an unresolved lineage (for example a missing base in file fallback), only the contract's own functions are roots.

**Constructor roots:** the contract's own constructor with a body. The phase is flagged `base_constructor_chain` when the lineage is unresolved or any base declares a constructor, because base-constructor composition is not reconstructed.

## 7. Operation sites (`recognize`, `operation_kind`, `EXTRA`)

An **operation site** is an AST node in a function or modifier body visited by the walk, located in a manifest file. Categories may overlap. The inventory can include operations inspected with an empty set of states, for example after a terminating statement. Being in the inventory does not imply that a pair exists.

| Category | Rule | Evidence level |
|---|---|---|
| state write | assignment, `++`, `--` or `delete` whose base target is a state variable. With a compiler declaration ID, the target must be among the indexed state declarations. Without one, a name match against the contract's variables and the non-private base variables is used | structural |
| call with value | a call whose expression has call options including `value` (`{value: …}`) | structural |
| transfer/send | a member call named `transfer` or `send` (also ERC-20 `transfer`) | name |
| role management | a call named `grantRole`, `_grantRole`, `revokeRole`, `_revokeRole` or `_setRoleAdmin` | name |
| selfdestruct | a call to the bare identifier `selfdestruct` | name |
| ownership, mint, burn, upgrade, pause, unpause | a call named as in `EXTRA` (for example `_mint`, `upgradeTo`, `_pause`); type conversions and struct constructors excluded | name; **resolved** if the call resolves to a declaration with a body |
| delegatecall | a member call `delegatecall` (typed when the type id contains `baredelegatecall`), a Yul `delegatecall`, or a legacy assembly token `delegatecall(` | solidity_typed / solidity_member / yul_structural / legacy_assembly_token |

## 8. Pairs, site labels and incomplete coverage (`unit_observations`, `summarize_direct`, `label`)

- **Pair:** (phase, contract, entry, site). From each root, a breadth-first visit over the edges accumulates the masks of each call and records, for each site reached, the set of masks with which it was reached.
- **Pair label** for an evidence criterion:
  - **G** if every observed mask carries a criterion tag;
  - **U** if none does;
  - **M** if some masks do and some do not.
- **Site label** in a phase: the same rule on the union of the masks of all its pairs in that phase. A site is M when one pair is G and another U, or when a single pair is M. The empty set means no observed entry; `{0}` means an observed alternative without evidence.
- **No observed entry:** the site is in the inventory but no pair of the phase reaches it.
- **Incomplete:** a pair is incomplete if the visit from its entry met any recorded frontier: those of §4 (`unresolved_modifier`, `multiple_modifier_placeholders`, `base_constructor_edge`, `legacy_do_while_continue_beyond_bound`), of §5 and of §6 (`base_constructor_chain`). This holds even if the frontier lies on a branch different from the one reaching the site. A missing base does not flag every pair automatically: only lookups that reach the unresolved-hierarchy rule record `incomplete_inheritance`, and a qualified `Base.f()` in that situation can leave without a frontier. A site is incomplete in a phase if any of its pairs in that phase is. The flag overlaps G/M/U.
- **Criteria (`MODES`):** `all` (any tag), `other` (OTHER only), `without_zero`, `without_origin`. The published Table 5 and B4 use phase `runtime`, units site and pair, evidence level `all_evidence`, criterion `all`. Table 5's "All sites" column uses the whole category inventory, including sites without a runtime entry.

## 9. What the definitions do not capture, by design

Reference S checks these, not reference D:
- path feasibility and the values of arguments;
- whether a candidate guard is an authorization check;
- whether a guard is necessary for the site it precedes;
- what a call on an external contract does;
- the semantics behind name-based categories (a function called `mint` may not mint).
