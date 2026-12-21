#!/bin/sh
# Install the pinned dependencies into lib/ (OpenZeppelin Contracts 4.9.6, forge-std 1.18.0); skip those already present.
set -e
cd "$(dirname "$0")"
[ -d lib/openzeppelin-contracts/contracts ] || forge install --no-git OpenZeppelin/openzeppelin-contracts@v4.9.6
[ -d lib/forge-std/src ] || forge install --no-git foundry-rs/forge-std@v1.18.0
