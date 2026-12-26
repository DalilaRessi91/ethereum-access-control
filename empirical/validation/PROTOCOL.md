# Blind validation of the AST analyzer: protocol

Status: draft, to be frozen before annotation starts. The annotation starts only on the sample drawn from the corrected analyzer run.

## 1. Purpose and scope

The validation answers three questions on a stratified sample of operation sites from the Zellic corpus.

| Question | What is checked |
|---|---|
| Q1 Correctness of the analysis | entry points, internal call chains, candidate guards on each chain, labels of entry–site pairs and of sites (guarded only, mixed, without identified guard only, no observed entry, incomplete coverage) |
| Q2 Meaning of the guards | whether each candidate guard restricts who may perform the operation, or has another purpose |
| Q3 Recognition of operations | whether each site is an instance of the category it is assigned, in particular for name-based categories |

Out of scope: modifying the analyzer, rerunning the corpus, changing the taxonomy or the detector benchmark, and any estimate of the corpus that was not sampled. The validation produces error rates per stratum and a classification of every disagreement. It does not produce corrected corpus statistics.

## 2. Two separate references for every judgment

Every item is annotated twice, against two different references. This separates analyzer errors from limits of the operational definitions.

- **Definition reference (D).** What the analyzer must output if it implements its written operational definitions correctly. The definitions are those in `SPEC.md` (§6), written from the code and confirmed by the sampler, not the annotator's opinion. A D-disagreement is a candidate implementation error.
- **Semantic reference (S).** What the code actually does: whether the operation is really the named operation, whether the guard really restricts the caller for that operation, whether the entry really reaches the site at runtime. An S-disagreement where D agrees is a limit of the operational definition, not a bug.

## 3. Blinding

1. The sampler draws the sample and holds the key. The annotator receives only the location of each sampled site (file, unit, byte range, line) and extracts the unit sources from the corpus itself. It does not see the category, the label, the entries, the guards or the stratum of any site, and does not query the database for the sampled sites before the freeze.
2. Sites are presented in a random order fixed by a seed, with strata mixed.
3. The annotator freezes the annotations by recording the SHA-256 of the three annotation files in `FREEZE.txt` before the key is released.
4. After the freeze, the sampler releases the key and the frozen annotations are compared with it. The annotator sees the analyzer output only in the adjudication phase (§8), and never edits frozen rows: corrections go in a separate adjudication column.

Known limit of the blinding: the annotator has read the analyzer code and the definitions. This is needed to annotate against reference D, so the annotator is blind to the outputs, not to the method.

## 4. Sample

The sampler draws the sample from the corrected run. Proposed strata, by site unless stated otherwise:

| Stratum | Size | Purpose |
|---|---|---|
| Guarded only, runtime | 25 | false guards (Q1, Q2) |
| Mixed, runtime | 25 | chains with and without guard (Q1) |
| Without identified guard only, runtime | 25 | missed guards (Q1) |
| No observed entry | 15 | missed entries or truly unreachable sites (Q1) |
| Incomplete coverage flag set | 10 | whether the frontier hides a guard or an entry |
| Name-based categories (ownership, mint, burn, upgrade, pause, unpause, role management, selfdestruct, transfer/send) | ≥ 3 per category, drawn inside the strata above where possible | Q3 |

Cross-cutting constraints: about half of the sites from typed units and half from file fallback; at most 2 sites per source file; state writes at most a third of the sample. Total about 100 sites. With 25 sites per stratum, an observed error rate of 10% has a 95% Wilson interval of roughly 3–26%. The intervals are reported as such; the sample estimates error rates per stratum, not corpus-level percentages.

The sampler records, for every stratum, the population size and the seed, so that the sampling can be reproduced.

## 5. What is annotated

For each sampled site the annotator works on the unit sources only.

**Site (sites.csv)**
- `is_operation_D`: does the node satisfy the written rule of some category, and which categories (may be several).
- `category_S`: what the operation actually does (for example a `mint` that only emits an event, a `transfer` that is an ERC-20 call rather than an ether transfer, a state write to a counter).
- `relevant_to_ac_S`: yes / no / unclear, with a one-line reason.

**Entries reaching the site (pairs.csv)**, one row per entry the annotator finds:
- `entry`: contract and function signature of the public or external runtime root, or the constructor for the construction phase.
- `chain`: the internal call chain from entry to site, as function names with line numbers.
- `reachable_D`: reachable under the analyzer's graph rules (resolved internal, inherited, private, super and library calls; no external dispatch, no delegatecall target).
- `reachable_S`: reachable at runtime, including through calls the graph rules exclude (`this.f()`, external self-calls) when they are visible in the unit.
- `guards`: IDs of the guard rows that apply on this chain.
- `label_D`: guarded / without identified guard / incomplete, under reference D.
- `label_S`: authorized / unrestricted / unclear, under reference S.

The site label (guarded only, mixed, without only, no entry) is derived from the pair rows, not annotated by hand.

**Guards (guards.csv)**, one row per condition that precedes the site on some chain:
- `location`: file and line of the condition, and the modifier or helper through which it applies.
- `candidate_D`: does it satisfy the candidate-guard rule (caller form, sender alias or `hasRole`), and which evidence tags apply (other, zero, origin).
- `kind_S`, one of:
  - `authorization`: restricts who may proceed (owner, role, whitelist, allowance in the caller's name used as permission);
  - `caller_validity`: checks a property of the caller that is not a permission (`msg.sender != address(0)`, `msg.sender == tx.origin` used as an anti-contract check);
  - `resource_check`: uses the caller only as a key (`balances[msg.sender] >= amount`);
  - `other`: reentrancy lock, timing, throttling, application logic;
  - `unclear`.
- `reason`: one or two lines with the code reference.

Every row has a `confidence` field (high / medium / low) and a free `note`. Every judgment cites file and line.

## 6. Frozen specification of the operational definitions

The D reference is `SPEC.md`, written by the annotator from the code of the exact analyzer revision used (script SHA-256 and study ID recorded in it), together with the list of changes since study `deb02496…` obtained by diffing the two scripts. The sampler confirms that `SPEC.md` matches the intended behaviour before annotation starts; where it does not, the point is resolved with the sampler before annotation. The annotator does not reinterpret the specification silently.

## 7. Measures

All measures are counts with denominators, per stratum and in total, with Wilson 95% intervals.

| Measure | Numerator / denominator |
|---|---|
| Operation precision (D) | sites satisfying the rule / sampled sites |
| Operation precision (S) | sites whose actual behaviour matches the category / sampled sites, per category |
| Entry recall (D) | analyzer entries matching annotator entries / annotator entries with `reachable_D` = yes |
| Entry precision (D) | matching entries / analyzer entries |
| Guard agreement (D) | pairs with the same `label_D` / pairs found by both |
| Site-label agreement (D) | sites with the same derived label / sampled sites, as a confusion matrix |
| Authorization share (S) | candidate guards with `kind_S` = authorization / candidate guards in the sample |
| Semantic gap | sites whose S label differs from the D label / sampled sites |

## 8. Adjudication

After the comparison, every disagreement receives exactly one cause:

| Cause | Meaning |
|---|---|
| `analyzer_error` | the analyzer output violates its written definition (reference D) |
| `definition_limit` | the analyzer follows its definition, but the definition misrepresents the code (reference S) |
| `annotator_error` | the frozen annotation is wrong; recorded, not deleted |
| `spec_ambiguity` | the specification allows both readings |
| `undetermined` | the evidence in the unit does not settle it |

The annotator proposes the cause with the evidence; an author decides the contested ones. The author of the analyzer does not adjudicate it.

## 9. Decision rule, fixed in advance

This is the last block of AST experiments. A rerun of the corpus is considered only if both hold:
1. an `analyzer_error` pattern is systematic (the same mechanism in at least 3 sampled sites, or more than 10% of a stratum), and
2. correcting it could change the direction or the order of magnitude of a claim stated in the paper.

Otherwise the errors and the definition limits are reported in the paper as measured, in the threats to validity and next to the affected tables. Definition limits never trigger a rerun: they are reported as properties of the operational definitions.

## 10. Files

| File | Content |
|---|---|
| `PROTOCOL.md` | this protocol |
| `SPEC.md` | operational definitions of the analyzed revision, written from the code |
| `sites.csv`, `pairs.csv`, `guards.csv` | the annotations (templates until annotation starts) |
| `FREEZE.txt` | hashes of the frozen annotation files and the date |
| `adjudication.csv` | one row per disagreement, with cause and evidence |
| `RESULTS.md` | measures of §7 and the adjudicated causes |
