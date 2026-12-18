# Run inside the Docker image (see README.md). `make tables` needs no tool and no network.
.PHONY: help tables test inputs tools smartbugs llm empirical-export empirical-ast

help:
	@echo "make tables            regenerate every table and number of the paper from the stored results, and check them"
	@echo "make test              run the Foundry validation tests (62 pairs, 15 DLT examples)"
	@echo "make inputs            check that tool_inputs/ match the benchmark sources and compiled artifacts"
	@echo "make tools             re-run the nine tools (outputs already present are kept)"
	@echo "make llm               query gpt-oss-120b on Groq (needs GROQ_API_KEY), k = 3"
	@echo "make empirical-export  rebuild results/empirical/ from the analysis database (DB=path STUDY=id)"
	@echo "make empirical-ast     re-run the AST analysis on the Zellic corpus (CORPUS=path; hours)"

tables:
	python3 evaluation/parse_results.py
	python3 evaluation/score.py
	python3 empirical/paper_tables.py
	python3 evaluation/paper_tables.py
	python3 evaluation/check_numbers.py

test:
	cd benchmark && ./setup.sh && forge test && FOUNDRY_PROFILE=dlt forge test
	python3 benchmark/check_manifest.py

inputs:
	cd benchmark && forge build && FOUNDRY_PROFILE=dlt forge build
	python3 tools/make_inputs.py --check

tools:
	tools/run_tools.sh

smartbugs:
	tools/run_smartbugs.sh

llm:
	python3 llm/run_groq.py --k 3

empirical-export:
	python3 empirical/export_aggregates.py $(DB) $(STUDY)

empirical-ast:
	python3 -u empirical/ac_ast.py --direct-operations --local-corpus $(CORPUS) --workers 8 --full
