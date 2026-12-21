# An Empirical Analysis of Access Control Patterns in Ethereum Smart Contracts — replication package

This repository contains everything needed to regenerate the tables and numbers of the paper
*An Empirical Analysis of Access Control Patterns in Ethereum Smart Contracts* (journal extension of
the DLT 2026 workshop paper *Access Control in Ethereum Smart Contracts*):

- the **empirical characterization** of 181,717 Solidity source files (AST analysis, Section 5);
- the **paired benchmark**: 140 vulnerable/corrected cases (137 pairs in the primary evaluation, two
  excluded B.3.1 pairs and one compositional case) and the 15 examples of the workshop paper, each
  validated by Foundry exploit tests;
- the **detection evaluation** of nine analysis tools and of five LLMs on the benchmark (Section 7),
  with the characterization of the tools' rules (`evaluation/rules/`).

All stored results are included, so every table can be rebuilt without running any tool.

## Quick start

```sh
docker build --platform linux/amd64 -t ac-artifact .
docker run --rm --platform linux/amd64 -v "$PWD:/artifact" ac-artifact make tables
```

`make tables` rebuilds every table from the stored results and compares each cell and each number
quoted in the text with the values printed in the paper; it ends with
`all tables and numbers match the paper`. Other targets (`make help`):

| Command | What it does | Time |
|---|---|---|
| `make tables` | parse raw tool outputs, score, generate all tables, check them against the paper | < 1 min |
| `make test` | install pinned dependencies and run the Foundry tests (578 for the pairs, 15 for the workshop examples) | ~2 min |
| `make inputs` | rebuild the tool inputs from the benchmark and check they equal the analysed ones | ~2 min |
| `make tools` | re-run the nine tools; outputs already in `results/raw/` are kept (delete a file to re-run it) | hours |
| `make smartbugs` | re-run Mando and CCC through SmartBugs (needs a SmartBugs 2.2.0 checkout and Docker) | hours |
| `make llm` | query `openai/gpt-oss-120b` and `qwen/qwen3.8-27b` on Groq, 3 runs per input (needs `GROQ_API_KEY`) | days (free tier) |
| `make llm-local` | query the local models through Ollama, 3 runs per input (`OLLAMA_HOST`) | days |
| `make rules` | rebuild the extended and filtered rule tables from the tool catalogues and the findings | < 1 min |
| `make spec` | rebuild `evaluation/spec/case_spec.csv` from the manifest and the sources | < 1 min |
| `make empirical-export DB=… STUDY=…` | rebuild `results/empirical/` from the analysis database | ~10 min |
| `make empirical-ast CORPUS=…` | re-run the AST analysis on the Zellic corpus | hours |

## Where each result comes from

| Paper | Generated file | Produced by |
|---|---|---|
| Table `tab:sender-checks` | `results/tables/sender_checks.tex` | `empirical/paper_tables.py` |
| Table `tab:condition-forms` | `results/tables/condition_forms.tex` | `empirical/paper_tables.py` |
| Table `tab:opz-ac-imports` | `results/tables/ac_abstractions.tex` | `empirical/paper_tables.py` |
| Table `tab:operation-inventory` | `results/tables/operation_inventory.tex` | `empirical/paper_tables.py` |
| Table `tab:phase-mode` | `results/tables/phase_mode.tex` | `empirical/paper_tables.py` |
| Numbers in Section 5 | `results/numbers_empirical.json` | `empirical/paper_tables.py` |
| Table `tab:mechanism-detection` | `results/tables/mechanism_detection.tex` | `evaluation/paper_tables.py` |
| Table `tab:missing-guards-operation` | `results/tables/missing_guards_operation.tex` | `evaluation/paper_tables.py` |
| Numbers in Sections 4 and 7 | `results/numbers.json` | `evaluation/paper_tables.py` |

## Layout

```
benchmark/      Foundry project: src/pairs (140 cases), src/dlt (15 workshop examples), test/ (exploit tests),
                manifest.csv (leaf, operation, guard form, vulnerable function, SHA-256 of every file)
tool_inputs/    the exact inputs given to the tools: flattened sources and compiled bytecode
tools/          tool installation (setup.sh, pinned requirements, patches), run_tools.sh, make_inputs.py
evaluation/     parse_results.py (raw outputs -> findings), spec/ (scoring criteria per rule and per case),
                score.py (finding labels and paired discrimination), paper_tables.py,
                check_numbers.py and the expected values printed in the paper
llm/            prompt, input preparation, Groq and Ollama clients, qualification of local models, JSON repair
empirical/      ac_ast.py (AST analysis), its regression tests, reference files, export_aggregates.py,
                paper_tables.py, trim_database.py
results/raw/    raw output of every tool (and of the LLM) on every input
results/derived findings and run status
results/scoring finding labels, input labels, pair outcomes and situations, other-leaf findings
results/empirical  aggregates exported from the analysis database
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

The criteria are fixed in `evaluation/spec/` before scoring and never derived from outputs:
`rule_properties.csv` lists the detector rules whose flagged condition can, on its own, make a
contract exploitable, with the property each detects and the taxonomy leaves of that property;
`case_spec.csv` gives, for every case, the relevant program locations and the properties that count
as exact. A finding at a relevant location is

- **exact (E)** — its property is one of the case's exact properties (the defect, or the unauthorized
  operation the attacker reaches through it);
- **partial (P)** — its property belongs to the case's leaf but is not exact for the case;
- **other leaf** — its property belongs to another leaf: recorded in `results/scoring/other_leaf.csv`,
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

## LLM

`llm/prepare_inputs.py` removes all comments from the benchmark sources (the workshop examples contain
explanatory comments) and keeps OpenZeppelin imports as imports. Every input is sent with the same
generic auditing prompt, JSON output, 3 independent runs per input, at most 6000 output tokens:

- on Groq (`llm/run_groq.py`): `openai/gpt-oss-120b` and `qwen/qwen3.8-27b`, provider defaults for
  temperature and reasoning effort;
- locally through Ollama (`llm/run_ollama.py`, temperature 1.0, context 16384 tokens): Gemma 4 26B,
  Nemotron 3 Nano 30B and GLM-4.7-Flash, admitted by the screening in `llm/QUALIFICATION.md`.

Responses rejected by the provider as invalid JSON are kept; `llm/repair_failed.py` recovers those
whose only problem is syntactic (unescaped quotes, literal escapes, trailing brackets), checking that
the repair can be undone exactly. Every response is stored in `results/raw/llm/<model>/`.

## Empirical characterization

The corpus is the Zellic Smart Contract Source Index
(`Zellic/smart-contract-fiesta` on Hugging Face, revision `ec612458a66d1228180cb2c8a3dc923fb546e0c7`),
restricted to the 181,717 files listed in `empirical/reference/sol_file_list.txt`. `empirical/ac_ast.py`
compiles each file (typed compilation unit when possible, file-level AST otherwise), extracts conditions,
authorization abstractions, operation sites and entry–site associations, and stores the evidence in an
SQLite database (about 20 GB). The aggregates used by the paper are stored in `results/empirical/`.
They are extracted from study `deb02496fd06929bd4fa7f3b2575f9da8ded368dab76f02c4a34b88b4a6ba869` by
`empirical/export_aggregates.py`. A reduced copy of the database containing only that study and the
replay of the workshop regex (`empirical/trim_database.py`) is archived on Zenodo (*DOI to be added*);
to rebuild the aggregates from it:

```sh
xz -d ac_ast_results.sqlite.xz && mv ac_ast_results.sqlite empirical/
make empirical-export DB=empirical/ac_ast_results.sqlite
```

To repeat the analysis itself, run `make empirical-ast CORPUS=…` on the corpus and then
`make empirical-export DB=empirical/ac_ast_results.sqlite STUDY=<new study id>`: a new run has a new
study identifier, since it hashes the analyzer. The comparison with the workshop regex uses a per-file
replay of the workshop implementation (table `ast_files_v2`), produced by `ac_ast.py --full` without
`--direct-operations`.

## License

Code under the MIT License; data (annotations, outputs, aggregates) under CC BY 4.0. See `LICENSE`.
