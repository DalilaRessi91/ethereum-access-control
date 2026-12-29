# Run inside the Docker image (see README.md). `make tables` needs no tool and no network.
.PHONY: help tables test inputs tools smartbugs llm llm-local rules spec agreement empirical-export empirical-inventory empirical-ast

help:
	@echo "make tables            regenerate every table and number of the paper from the stored results, and check them"
	@echo "make test              run the Foundry validation tests (140 cases, 15 DLT examples)"
	@echo "make inputs            check that tool_inputs/ match the benchmark sources and compiled artifacts"
	@echo "make tools             re-run the nine tools (outputs already present are kept)"
	@echo "make llm               query gpt-oss-120b and qwen3.8-27b on Groq (needs GROQ_API_KEY), k = 3"
	@echo "make llm-local         query the local models through Ollama (OLLAMA_HOST), k = 3"
	@echo "make rules             rebuild the extended and filtered rule tables (evaluation/rules/)"
	@echo "make spec              rebuild the per-case scoring specification (evaluation/spec/case_spec.csv)"
	@echo "make agreement         compare the final annotation of the LLM findings with the second one"
	@echo "make empirical-export  rebuild results/empirical/ from the analysis database (DB=path CORPUS=path)"
	@echo "make empirical-inventory  rebuild the operation inventory split by OpenZeppelin provenance (DB=path CORPUS=path)"
	@echo "make empirical-ast     re-run the AST analysis on the Zellic corpus (CORPUS=path; hours)"

tables:
	python3 evaluation/parse_results.py
	python3 evaluation/score.py
	python3 evaluation/llm_findings.py
	python3 evaluation/pair_results.py
	python3 evaluation/paper_numbers.py
	python3 evaluation/error_analysis.py
	python3 evaluation/annotation_agreement.py > /dev/null
	python3 empirical/paper_numbers.py
	python3 evaluation/check_paper.py

agreement:
	python3 evaluation/annotation_agreement.py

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
	python3 tools/raw_outputs.py unpack
	tools/run_tools.sh
	python3 tools/raw_outputs.py pack

smartbugs:
	python3 tools/raw_outputs.py unpack smartbugs
	tools/run_smartbugs.sh
	python3 tools/raw_outputs.py pack smartbugs

llm:
	python3 llm/responses.py unpack
	python3 llm/run_groq.py --model openai/gpt-oss-120b --k 3
	python3 llm/run_groq.py --model qwen/qwen3.8-27b --k 3
	python3 llm/responses.py pack

llm-local:
	python3 llm/responses.py unpack
	for m in nemotron-3-nano:30b glm-4.7-flash:q4_K_M; do python3 llm/run_ollama.py --model $$m --k 3; done
	python3 llm/responses.py pack

rules:
	python3 evaluation/rules/build_extended.py
	python3 evaluation/rules/write_filtered_md.py

spec:
	python3 evaluation/spec/build_spec.py

empirical-export:
	python3 empirical/export_aggregates.py $(DB)
	python3 empirical/condition_shapes.py $(DB) $(CORPUS)

empirical-inventory:
	python3 empirical/inventory_and_sample.py --db $(DB) --corpus $(CORPUS) --table-only

empirical-ast:
	python3 -u empirical/ac_ast.py --direct-operations --local-corpus $(CORPUS) --workers 8 --full
