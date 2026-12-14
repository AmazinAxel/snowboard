#!/usr/bin/env bash
# Ergogen (npm pkg, run via bun) -> pcb/ergogen/out. -d keeps points.yaml.
set -euo pipefail
cd "$(dirname "$0")/../ergogen"
rm -rf out
bun x ergogen@4 config.yaml -d -o out
