#!/usr/bin/env bash
# Run the evaluated tools on tool_inputs/ and write raw outputs to results/raw/<tool>/.
# Usage: tools/run_tools.sh [slither semgrep solhint smartcheck mythril aderyn wake somo achecker]
# Existing outputs are kept (delete a file to re-run that input). Runs inside the Docker image (see Dockerfile).
set -u
T=$(cd "$(dirname "$0")" && pwd); ROOT=$(dirname "$T"); E=${TOOLS_ENV:-$T/env}
IN=$ROOT/tool_inputs; RAW=$ROOT/results/raw
TOOLS=${*:-slither semgrep solhint smartcheck mythril aderyn wake somo achecker}
lim() { local s=$1; shift; perl -e 'alarm shift; exec @ARGV' "$s" "$@"; }   # time limit in seconds
solc_of() { if grep -q "pragma solidity 0.4\|pragma solidity ^0.4" "$1"; then echo 0.4.24; elif grep -q "\^0.8.20" "$1"; then echo 0.8.20; else echo 0.8.19; fi; }
# SHARD=k/n runs only every n-th input starting from the k-th (k = 0..n-1), to split a slow tool over containers.
shard() { if [ -n "${SHARD:-}" ]; then awk -v k="${SHARD%/*}" -v n="${SHARD#*/}" '(NR-1) % n == k'; else cat; fi; }
inputs() { ls -d "$IN"/dlt/* "$IN"/pairs/* | shard; }

for tool in $TOOLS; do
  O=$RAW/$tool; mkdir -p "$O"
  case $tool in
  slither) for d in $(inputs); do id=$(basename "$d"); f=$(ls "$d"/*.sol); [ -f "$O/$id.json" ] && continue
      PATH="$E/slither/bin:$PATH" SOLC_VERSION=$(solc_of "$f") lim 600 "$E/slither/bin/slither" "$f" --json "$O/$id.json" > "$O/$id.log" 2>&1; echo "exit $?" >> "$O/$id.log"; done ;;
  semgrep) for d in $(inputs); do id=$(basename "$d"); f=$(ls "$d"/*.sol); [ -f "$O/$id.json" ] && continue
      lim 600 "$E/slither/bin/semgrep" --metrics=off --quiet --config "$E/semgrep-rules/solidity" --json -o "$O/$id.json" "$f" > "$O/$id.log" 2>&1; done ;;
  solhint) for d in $(inputs); do id=$(basename "$d"); f=$(ls "$d"/*.sol); [ -f "$O/$id.json" ] && continue
      "$E/node/node_modules/.bin/solhint" --config "$T/solhint.json" -f json "$f" > "$O/$id.json" 2> "$O/$id.log"; done ;;
  smartcheck) CP="$E/node/node_modules/@smartdec/smartcheck/jdeploy-bundle/smartcheck-2.0-jar-with-dependencies.jar:$(ls "$E"/jaxb/*.jar | tr '\n' ':')"
      for d in $(inputs); do id=$(basename "$d"); [ -f "$O/$id.txt" ] && continue
      lim 600 java -cp "$CP" ru.smartdec.smartcheck.app.cli.Tool -p "$d" > "$O/$id.txt" 2>&1; done ;;
  mythril) for d in $(inputs); do id=$(basename "$d"); f=$(ls "$d"/*.sol); main=$(basename "$f" .sol); [ -f "$O/$id.json" ] && continue
      (cd /tmp && PATH="$E/solc/$(solc_of "$f"):$PATH" lim 900 "$E/mythril/bin/myth" analyze "$f:$main" -o json --execution-timeout 300 > "$O/$id.json" 2> "$O/$id.err"; echo "exit $?" >> "$O/$id.err"); done ;;
  aderyn) for d in $(inputs); do id=$(basename "$d"); f=$(ls "$d"/*.sol); [ -f "$O/$id.json" ] && continue; w=$(mktemp -d); cp "$d"/*.sol "$w"/
      (cd "$w" && timeout 600 aderyn . -i "$(basename "$f")" -o "$O/$id.json" --skip-update-check > "$O/$id.log" 2>&1; echo "exit $?" >> "$O/$id.log"); rm -rf "$w"; done ;;
  wake) for d in $(inputs); do id=$(basename "$d"); [ -f "$O/$id.json" ] && continue; ws=$(mktemp -d); cp "$d"/*.sol "$ws"/
      (cd "$ws" && "$E/wake/bin/wake" detect --export json all > "$O/$id.log" 2>&1; echo "exit $?" >> "$O/$id.log")
      if [ -f "$ws/.wake/detections.json" ]; then cp "$ws/.wake/detections.json" "$O/$id.json"; else echo '{"error":"no detections file"}' > "$O/$id.json"; fi; rm -rf "$ws"; done ;;
  somo) for d in $(inputs); do id=$(basename "$d"); f=$(ls "$d"/*.sol); [ -f "$O/$id.txt" ] && continue
      case $(solc_of "$f") in 0.4.24) v=v0.4.24+commit.e67f0147;; 0.8.20) v=v0.8.20+commit.a1b79de6;; *) v=v0.8.19+commit.7dd6d404;; esac
      printf '{"ContractName": "%s", "CompilerVersion": "%s"}' "$(basename "$f" .sol)" "$v" > "$O/$id.setting.json"
      (cd "$E/SoMo" && PATH="$E/somo/bin:$PATH" lim 900 "$E/somo/bin/python" somo -c "$f" -s "$O/$id.setting.json" > "$O/$id.txt" 2>&1; echo "exit $?" >> "$O/$id.txt"); done ;;
  achecker) # runtime bytecode; 900 s per input, inputs that time out are retried once with 2700 s
      for d in $(ls -d "$IN"/dlt_bin/* "$IN"/pairs_bin/* | shard); do id=$(basename "$d"); f=$(ls "$d"/*.rt.hex 2>/dev/null) || continue
        if [ ! -f "$O/$id.txt" ] || { grep -q "^exit 142" "$O/$id.txt" && [ ! -f "$O/$id.retried" ]; }; then
          s=900; [ -f "$O/$id.txt" ] && { s=2700; touch "$O/$id.retried"; }
          (cd "$E/AChecker" && lim $s "$E/achecker/bin/python" bin/achecker.py -f "$f" -b -m 4 > "$O/$id.txt" 2>&1; echo "exit $?" >> "$O/$id.txt"); fi; done ;;
  *) echo "unknown tool $tool" ;;
  esac
done
