#!/usr/bin/env bash
# Mando and CCC through SmartBugs 2.2.0 (https://github.com/smartbugs/smartbugs).
# Usage: SMARTBUGS=/path/to/smartbugs tools/run_smartbugs.sh
# Raw results: results/raw/smartbugs/<tool>/<runid>/<v1|v2>/<input_id>/result.json
# (the existing runs were made when tool_inputs/dlt and tool_inputs/pairs were named v1 and v2).
set -u
ROOT=$(cd "$(dirname "$0")/.." && pwd); IN=$ROOT/tool_inputs; O=$ROOT/results/raw/smartbugs
cd "${SMARTBUGS:?set SMARTBUGS to a SmartBugs 2.2.0 checkout}"
for tool in mando ccc; do
  ./smartbugs -t "$tool" -f "$IN:dlt/*/*.sol" "$IN:pairs/*/*.sol" --main --processes 1 --timeout 3000 --mem-limit 5g \
    --runid rerun --results "$O/\${TOOL}/\${RUNID}/\${RELDIR}" --json --quiet
done
