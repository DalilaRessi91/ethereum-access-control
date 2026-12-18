#!/usr/bin/env bash
# Install eight of the nine evaluated tools, at the evaluated versions, into tools/env/.
# Used by the Dockerfile; Aderyn 0.6.8 is copied into the image from smartbugs/aderyn:0.6.8.
# Requires: python3.8, python3.10, python3.12 (override with PY38/PY310/PY312), node + npm,
# Java >= 11, git, curl.
set -euo pipefail
cd "$(dirname "$0")"; T=$PWD; E=$T/env; mkdir -p "$E"
PY38=${PY38:-python3.8}; PY310=${PY310:-python3.10}; PY312=${PY312:-python3.12}

venv() { "$1" -m venv "$E/$2"; "$E/$2/bin/pip" install -q --upgrade pip; "$E/$2/bin/pip" install -q -r "$T/requirements/$3"; }
venv "$PY312" slither  slither_semgrep.txt     # Slither 0.11.6, Semgrep 1.189.0
venv "$PY312" wake     wake.txt                # Wake 5.0.0
venv "$PY310" mythril  mythril.txt             # Mythril 0.24.8
venv "$PY310" somo     somo.txt                # SoMo dependencies
venv "$PY38"  achecker achecker.txt            # AChecker dependencies

# Solidity compilers used by the benchmark
for v in 0.4.24 0.8.19 0.8.20; do
  "$E/slither/bin/solc-select" install "$v" >/dev/null
  mkdir -p "$E/solc/$v"; ln -sf "$HOME/.solc-select/artifacts/solc-$v/solc-$v" "$E/solc/$v/solc"
done

# Solhint 6.0.0 and SmartCheck 2.0.1 (npm); JAXB for SmartCheck on Java >= 11
mkdir -p "$E/node" && cp "$T/package.json" "$E/node/" && (cd "$E/node" && npm install --silent)
mkdir -p "$E/jaxb"; M=https://repo1.maven.org/maven2
for j in javax/xml/bind/jaxb-api/2.3.1/jaxb-api-2.3.1.jar com/sun/xml/bind/jaxb-core/2.3.0.1/jaxb-core-2.3.0.1.jar \
         com/sun/xml/bind/jaxb-impl/2.3.1/jaxb-impl-2.3.1.jar javax/activation/activation/1.1.1/activation-1.1.1.jar; do
  curl -sfL -o "$E/jaxb/$(basename $j)" "$M/$j"
done

# Semgrep rules (Decurity v1.2.1), AChecker (e4e47ef) and SoMo (d292474), with the patches in patches/
clone() { git clone -q "$1" "$E/$2" && git -C "$E/$2" checkout -q "$3"; }
clone https://github.com/Decurity/semgrep-smart-contracts.git semgrep-rules v1.2.1
clone https://github.com/DependableSystemsLab/AChecker.git AChecker e4e47efb7f39bc15425fca5568528386abe3cadc
clone https://github.com/VPRLab/SoMo.git SoMo d292474
git -C "$E/AChecker" apply "$T/patches/achecker.patch"
git -C "$E/SoMo" apply "$T/patches/somo.patch"
"$E/achecker/bin/pip" install -q -e "$E/AChecker"

echo "tools installed in $E"
