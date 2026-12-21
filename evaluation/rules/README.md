# Detector rules: characterization (Table 9, extended and filtered)

1. `extract_catalogs.sh` (inside the Docker image) extracts the rule catalogues of the evaluated
   tool versions into `catalogs/` (not versioned); `build_catalog.py` lists them in `catalog_raw.csv`.
2. `rows.py`: the rules related, or possibly related, to access control, with the property each
   implements (read in the tool's source where available), evidence class, leaf and the benchmark
   cases inside its trigger. `alone.py`: whether the flagged condition alone is exploitable.
3. `build_extended.py` adds where each rule fired (from `results/derived/findings.csv`) and writes
   `table9_extended.csv` and `excluded_rules.csv`; `filter.py` keeps the rules whose flagged
   condition can on its own make a contract exploitable (`table9_filtered.csv`);
   `write_filtered_md.py` writes `TABLE9_FILTERED.md`. `TABLE9_EXTENDED.md` is the review document.

The kept rules, with their properties, are the input of the scoring (`../spec/rule_properties.csv`).
