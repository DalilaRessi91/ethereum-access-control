# Access Control in Ethereum Smart Contracts: An Empirical Study of Patterns, Vulnerabilities and Detection — replication package

This repository contains everything needed to regenerate the tables and numbers of the paper
*Access Control in Ethereum Smart Contracts: An Empirical Study of Patterns, Vulnerabilities and Detection* (journal extension of
the DLT 2026 workshop paper *Access Control in Ethereum Smart Contracts*):

- the **empirical characterization** of 181,378 Solidity source files (AST analysis, Sections 4 and 5);
- the **paired benchmark**: 140 vulnerable/corrected cases (137 pairs in the primary evaluation, two excluded
  B.3.1 pairs and one compositional case) and the 15 examples of the workshop paper, each validated by Foundry
  exploit tests;
- the **detection evaluation** of nine detectors and seven language models (Sections 7 and 8), with the
  characterization of the detectors' rules (`evaluation/rules/`) and the annotation of the models' findings
  (`evaluation/annotation/`).

All stored results are included, so every table can be rebuilt without running any tool.

## Quick start

```sh
docker build --platform linux/amd64 -t ac-artifact .
docker run --rm --platform linux/amd64 -v "$PWD:/artifact" ac-artifact make tables
```

`make tables` recomputes the tables and the numbers quoted in the text from the stored results and compares them
with the values printed in the paper (`evaluation/paper_values.json`). It ends with
`1405 values of the paper checked: all match`. It uses only the Python standard library, so it also runs without
Docker. Other targets (`make help`):

| Command | What it does | Time |
|---|---|---|
| `make tables` | parse the raw outputs, score them, recompute tables and numbers, check them against the paper | < 1 min |
| `make agreement` | (also part of `make tables`) compare the final annotation of the LLM findings with the second, independent one | < 1 min |
| `make test` | install pinned dependencies and run the Foundry tests (578 for the pairs, 15 for the workshop examples) | ~2 min |
| `make inputs` | rebuild the tool inputs from the benchmark and check they equal the analysed ones | ~2 min |
| `make tools` | re-run the nine tools; outputs already stored are kept (unpack them and delete a file to re-run it) | hours |
| `make smartbugs` | re-run Mando and CCC through SmartBugs (needs a SmartBugs 2.2.0 checkout and Docker) | hours |
| `make llm` | query `openai/gpt-oss-120b` and `qwen/qwen3.8-27b` on Groq, 3 runs per input (needs `GROQ_API_KEY`) | days (free tier) |
| `make llm-local` | query Nemotron and GLM through Ollama, 3 runs per input (`OLLAMA_HOST`) | days |
| `make rules` | rebuild the extended and filtered rule tables from the tool catalogues and the findings | < 1 min |
| `make spec` | rebuild `evaluation/spec/case_spec.csv` from the manifest and the sources | < 1 min |
| `make empirical-export DB=… CORPUS=…` | rebuild `results/empirical/` from the analysis database and the corpus | ~3 min |
| `make empirical-inventory DB=… CORPUS=…` | rebuild `results/empirical/operation_inventory.csv` | minutes |
| `make empirical-ast CORPUS=…` | re-run the AST analysis on the Zellic corpus | hours |

## Where each result comes from

| Paper | Values | Computed by | From |
|---|---|---|---|
| Section 4.5 (validation of the analyzer) | `results/paper_empirical.json` | `empirical/paper_numbers.py` | `empirical/validation/` |
| Section 5 and Appendix B: tables of the conditions, abstractions, OpenZeppelin contracts, operations and robustness; figure of the guards | `results/paper_empirical.json` | `empirical/paper_numbers.py` | `results/empirical/*.csv` |
| Section 8: coverage, operations, mechanisms, performance | `results/paper_detection.json` | `evaluation/paper_numbers.py` | `results/scoring/` |
| Section 8.3: error analysis, and exact findings that the models do not mark as access control | `results/paper_errors.json` | `evaluation/error_analysis.py` | `results/scoring/`, `evaluation/annotation/`, `results/raw/llm/` |
| Threats to validity: agreement between the two annotations | `results/paper_agreement.json` | `evaluation/annotation_agreement.py` | `evaluation/annotation/second_annotation.csv` |
| Appendix C: detection rules | `results/paper_detection.json` | `evaluation/paper_numbers.py` | `evaluation/rules/table9_filtered.csv` |

## Layout

```
benchmark/      Foundry project: src/pairs (140 cases), src/dlt (15 workshop examples), test/ (exploit tests),
                manifest.csv (subcategory, operation, guard form, vulnerable function, SHA-256 of every file)
tool_inputs/    the exact inputs given to the tools: flattened sources and compiled bytecode
tools/          tool installation (setup.sh, pinned requirements, patches), run_tools.sh, make_inputs.py
evaluation/     parse_results.py (raw outputs -> findings), spec/ (scoring criteria per rule and per case), score.py
                (labels of the findings), llm_findings.py, pair_results.py (outcome of every pair), paper_numbers.py,
                error_analysis.py, check_paper.py and paper_values.json (values printed in the paper)
  annotation/   instructions.md, second_annotation.csv, decisions.csv (changes after the comparison),
                AUTHOR_REVIEW.md and author_review.csv (31 findings reviewed by an author), error_*.csv (error classes)
  rules/        catalogue of the detectors' rules and selection of the 61 kept ones
llm/            prompt, input preparation, Groq, Ollama and llama.cpp clients, qualification of local models, JSON repair
empirical/      ac_ast.py (AST analysis) and its regression tests, export_aggregates.py, condition_shapes.py and
                inventory_and_sample.py (database -> results/empirical), paper_numbers.py, trim_database.py,
                validation/ (blind validation of the analyzer), reference/
results/raw/        raw outputs: one archive per detector (tools/raw_outputs.py unpacks them) and, in llm/, one .jsonl file
                    per model and repetition (llm/responses.py)
results/derived/    findings and run status
results/scoring/    labels of the findings and outcomes of the pairs
results/empirical/  aggregates exported from the analysis database
```

## Benchmark

Each pair has a vulnerable version (`*_vul.sol`) and a corrected version (`*_safe.sol`) that differ only
in the designated defect. Four tests per pair check that the exploit succeeds on the vulnerable version,
fails on the corrected one, and that the intended authorized use works on both. Passing tests establish
the behaviour under those scenarios; they do not prove the absence of other defects. Twenty pairs
represent the defects that a detector rule flags and no other case covered, in the form the rule
recognizes (column `origin` of the manifest; see `evaluation/rules/`). Pairs `B31_01` and
`B31_02` concern storage confidentiality rather than B.3.1 as defined and are excluded from the primary
evaluation (`in_primary_evaluation = no` in the manifest). Solidity 0.8.19 (0.4.24 for four legacy
pairs), EVM `paris`, OpenZeppelin Contracts 4.9.6, forge-std 1.18.0.

## Evaluation criteria

The paper calls the fifteen lowest-level categories of the taxonomy *subcategories*; the data files and the scripts
call them *leaves* (columns `leaf` and `leaves`, label `other leaf`).

The criteria are fixed in `evaluation/spec/` before scoring and never derived from outputs:
`rule_properties.csv` lists the detector rules whose flagged condition can, on its own, make a
contract exploitable, with the property each detects and the taxonomy subcategories of that property;
`case_spec.csv` gives, for every case, the relevant program locations and the properties that count
as exact. A finding at a relevant location is

- **Exact (E)** — its property is one of the case's exact properties (the defect, or the unauthorized
  operation the attacker reaches through it);
- **Partial (P)** — its property belongs to the case's subcategory but is not exact for the case;
- **other leaf** — its property belongs to another subcategory: recorded in `results/scoring/other_leaf.csv`,
  never counted;
- **none** — anything else.

A pair is *distinguished* when the vulnerable version has a finding of the required level and the
corrected version has none, computed with **E** and with **E+P** (adding partial findings can also lose
a pair). For each tool only pairs whose two inputs were analysed completely are counted; partial
analyses (SmartCheck parse errors), timeouts and failures are reported separately. Every pair also
gets a situation: detected, both versions reported, safe only, missed, exact rule not applicable to
the form of the case (`spec/form_mismatch.csv`), no exact rule. Outputs: `results/scoring/`.

## Tools

| Tool | Version | Input | Time limit |
|---|---|---|---|
| Slither | 0.11.6 | flattened source | 600 s |
| Mythril | 0.24.8 (`--execution-timeout 300`) | flattened source | 900 s |
| Aderyn | 0.6.8 | flattened source | 600 s |
| Semgrep | 1.189.0, Decurity rules v1.2.1 | flattened source | 600 s |
| Solhint | 6.0.0 (`solhint:all`) | flattened source | – |
| SmartCheck | 2.0.1 | flattened source | 600 s |
| Wake | 5.0.0 (`detect all`) | flattened source | – |
| SoMo | VPRLab/SoMo d292474 + `tools/patches/somo.patch` | flattened source | 900 s |
| AChecker | DependableSystemsLab/AChecker e4e47ef + `tools/patches/achecker.patch` | runtime bytecode | 900 s; timeouts retried with 2700 s (see below) |
| Mando, CCC | SmartBugs 2.2.0 images | flattened source | 3000 s |

AChecker timeouts on the first 117 pairs, the compositional case and B11_39-B11_41 were retried once
with a 2700 s limit; none of the 26 retries completed (19 timed out again, 5 crashed, 2 were
interrupted). The retry was therefore not applied to the remaining pairs added from the detector
rules, whose timeouts are reported after the 900 s attempt.

The patches only make the tools run on the evaluation machine (a resource limit unsupported on macOS;
the SoMo compiler switcher). The stored results were produced on macOS 14 (Apple M3); absolute paths in
the raw outputs were replaced by `/artifact`, `/opt/tools/env` and `/home/user`.

## Language models

`llm/prepare_inputs.py` removes all comments from the benchmark sources (the workshop examples contain
explanatory comments) and keeps OpenZeppelin imports as imports. Every model has 3 independent runs per input.

- `openai/gpt-oss-120b` and `qwen/qwen3.8-27b` on Groq (`llm/run_groq.py`) and Nemotron 3 Nano 30B and GLM-4.7-Flash
  through Ollama (`llm/run_ollama.py`, temperature 1.0, context 16384 tokens) receive the same generic auditing prompt
  with JSON output. For each finding the model also states whether it concerns access control (field `access_control`);
  the answer does not affect the scoring and is analysed separately (Section 8.3). The local models passed the screening in `llm/QUALIFICATION.md`.
- HKT-SmartAudit 8B, TrustLLM 7B and EVuLLM 7B are served by llama.cpp and receive the prompts of their authors
  (`llm/run_finetuned.py`; `llm/merge_lora.py` merges the EVuLLM adapter). The last two answer only safe or vulnerable.

Responses rejected as invalid JSON are kept; `llm/repair_failed.py` recovers those whose only problem is syntactic
(unescaped quotes, literal escapes, trailing brackets), checking that the repair can be undone exactly. Every response
is stored in `results/raw/llm/<model>__r<run>.jsonl`, one per line; `llm/responses.py` unpacks them to one file per
response, so that a new run skips the inputs already answered, and packs them again. One input has no valid response after ten
attempts (GLM-4.7-flash, repetition 2, `B11_12_safe`) and counts as a failed analysis.

The property stated by each finding at a relevant location is in `evaluation/spec/llm_properties.csv`, assigned
following `evaluation/annotation/instructions.md`.

## Empirical characterization

The corpus is the Zellic Smart Contract Source Index
(`Zellic/smart-contract-fiesta` on Hugging Face, revision `ec612458a66d1228180cb2c8a3dc923fb546e0c7`),
restricted to the 181,717 files listed in `empirical/reference/sol_file_list.txt`. `empirical/ac_ast.py`
compiles each file (typed compilation unit when possible, file-level AST otherwise), extracts conditions,
authorization abstractions, operation sites and entry–site associations, and stores the evidence in an SQLite database
(about 20 GB). The aggregates used by the paper are in `results/empirical/`. They come from study
`a8827e47de2976839549f8a5b9cb1b22130bebfff38928bfca9e5265013f416f`. A reduced copy of the database containing only that
study and the replay of the workshop regex (`empirical/trim_database.py`) will be archived on Zenodo (*DOI to be added*).

To repeat the analysis, run `make empirical-ast CORPUS=…`, set `DIRECT_STUDY` in `empirical/export_aggregates.py` to the
identifier of the new study (it hashes the analyzer) and run `make empirical-export` and `make empirical-inventory`. The
comparison with the workshop regex uses a per-file replay of the workshop implementation (table `ast_files_v2`), produced
by `ac_ast.py --full` without `--direct-operations`.

## License

Code under the MIT License; data (annotations, outputs, aggregates) under CC BY 4.0. See `LICENSE`.
