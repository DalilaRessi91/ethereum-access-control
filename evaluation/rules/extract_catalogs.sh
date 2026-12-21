#!/usr/bin/env bash
# Extract the rule catalogues of the evaluated tool versions from the Docker image into
# evaluation/rules/catalogs/ (not versioned: third-party sources). Run from the repository root:
#   docker run --rm --platform linux/amd64 -v "$PWD":/artifact -w /artifact --entrypoint bash \
#     ac-artifact:latest evaluation/rules/extract_catalogs.sh
set -eu
E=${TOOLS_ENV:-/opt/tools/env}; O=evaluation/rules/catalogs; mkdir -p "$O"
"$E"/slither/bin/slither --list-detectors-json > "$O"/slither.json
"$E"/mythril/bin/myth list-detectors > "$O"/mythril.txt 2>&1
aderyn registry > "$O"/aderyn_registry.txt 2>&1
cp -r "$E"/semgrep-rules "$O"/semgrep-rules
mkdir -p "$O"/solhint && cp -r "$E"/node/node_modules/solhint/lib/rules "$O"/solhint/
mkdir -p "$O"/wake && cp "$(ls -d "$E"/wake/lib/python3*/site-packages)"/wake_detectors/*.py "$O"/wake/
python3 - "$E" "$O" <<'PY'
import sys, zipfile
E, O = sys.argv[1:]
z = zipfile.ZipFile(f"{E}/node/node_modules/@smartdec/smartcheck/jdeploy-bundle/smartcheck-2.0-jar-with-dependencies.jar")
open(f"{O}/smartcheck-solidity-rules.xml", "wb").write(z.read("solidity-rules.xml"))
PY
echo "catalogues in $O"
