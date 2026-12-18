#!/bin/sh
# Install the pinned dependencies into lib/ (OpenZeppelin Contracts 4.9.6, forge-std 1.18.0).
set -e
cd "$(dirname "$0")"
forge install --no-git OpenZeppelin/openzeppelin-contracts@v4.9.6 foundry-rs/forge-std@v1.18.0
