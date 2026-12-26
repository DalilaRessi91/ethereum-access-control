# Blind validation of the AST analyzer (Section 4.5)

A stratified sample of 100 operation sites of the Zellic corpus, annotated by an annotator who did not see the
analyzer's output, then compared with it.

| File | Content |
|---|---|
| `PROTOCOL.md` | the validation protocol: questions, the two references (definition D, semantics S), procedure, measures |
| `SPEC.md` | reference D: the analyzer's operational definitions, written from the analyzed revision of `empirical/ac_ast.py` |
| `SAMPLING.md` | how the sample was drawn (study id, seed, strata, populations) |
| `sample_blind.csv` | what the annotator received: the location of each sampled site |
| `sample_key.csv` | the analyzer's output for the sampled sites, released after the annotations were frozen |
| `sites.csv`, `pairs.csv`, `guards.csv` | the frozen annotations (hashes in `FROZEN.sha256`) |
| `comparison.csv` | one row per compared field: annotator, analyzer, agreement |
| `measures.csv`, `MEASURES.md` | the measures reported in the paper, with Wilson intervals, before adjudication |

Numbers quoted in Section 4.5: site classification 95/100 (`site_label_agreement_D`, runtime), guard evidence of the matched
entry–site pairs 148/161, 92% (`guard_agreement_D`), operation semantics 86/100 (`operation_precision_S`, all categories; by
category, 11 call-with-value sites have an amount that could not be established), and 8 sites with a semantic gap,
all in the mixed stratum (`semantic_gap`, runtime).

Verify the annotations: `shasum -a 256 -c FROZEN.sha256`.
