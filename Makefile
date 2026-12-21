# Run inside the Docker image (see README.md). `make tables` needs no tool and no network.
.PHONY: help tables test inputs tools smartbugs llm llm-local rules spec empirical-export empirical-ast

help:
	@echo "make tables            regenerate every table and number of the paper from the stored results, and check them"
	@echo "make test              run the Foundry validation tests (140 cases, 15 DLT examples)"
	@echo "make inputs            check that tool_inputs/ match the benchmark sources and compiled artifacts"
	@echo "make tools             re-run the nine tools (outputs already present are kept)"
	@echo "make llm               query gpt-oss-120b and qwen3.8-27b on Groq (needs GROQ_API_KEY), k = 3"
	@echo "make llm-local         query the local models through Ollama (OLLAMA_HOST), k = 3"
	@echo "make rules             rebuild the extended and filtered rule tables (evaluation/rules/)"
	@echo "make spec              rebuild the per-case scoring specification (evaluation/spec/case_spec.csv)"
	@echo "make empirical-export  rebuild results/empirical/ from the analysis database (DB=path STUDY=id)"
	@echo "make empirical-ast     re-run the AST analysis on the Zellic corpus (CORPUS=path; hours)"

tables:
	python3 evaluation/parse_results.py
	python3 evaluation/score.py
	python3 empirical/paper_tables.py
	python3 evaluation/paper_tables.py
	python3 evaluation/check_numbers.py

test:
	# PoCs run on the Prague hard fork; contracts are compiled for Paris (0.8.19) and Constantinople (0.4.24).
	cd benchmark && ./setup.sh && forge test --evm-version prague --out out/prague --cache-path cache/prague \
	  && FOUNDRY_PROFILE=dlt forge test --evm-version prague --out out/prague-dlt --cache-path cache/prague-dlt
	python3 benchmark/check_manifest.py
	cd benchmark && python3 check_axes.py

inputs:
	cd benchmark && forge build && FOUNDRY_PROFILE=dlt forge build
	python3 tools/make_inputs.py --check

tools:
	tools/run_tools.sh

smartbugs:
	tools/run_smartbugs.sh

llm:
	python3 llm/run_groq.py --model openai/gpt-oss-120b --k 3
	python3 llm/run_groq.py --model qwen/qwen3.8-27b --k 3

# Repetition-major over the three qualified local models; Gemma 4 26B gets at most 3 attempts per
# input (see llm/QUALIFICATION.md).
llm-local:
	for k in 1 2 3; do \
	  python3 llm/run_ollama.py --model gemma4:26b --k $$k --attempts 3; \
	  python3 llm/run_ollama.py --model nemotron-3-nano:30b --k $$k; \
	  python3 llm/run_ollama.py --model glm-4.7-flash:q4_K_M --k $$k; \
	done

rules:
	python3 evaluation/rules/build_extended.py
	python3 evaluation/rules/write_filtered_md.py

spec:
	python3 evaluation/spec/build_spec.py

empirical-export:
	python3 empirical/export_aggregates.py $(DB) $(STUDY)

empirical-ast:
	python3 -u empirical/ac_ast.py --direct-operations --local-corpus $(CORPUS) --workers 8 --full
