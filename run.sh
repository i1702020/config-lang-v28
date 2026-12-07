#!/usr/bin/env bash
# Run the configuration language translator.
# Usage:
#   ./run.sh -o output.json < input.conf
#   echo 'let X = 0o10 { a : @(X 1 +) }' | ./run.sh -o out.json

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export PYTHONPATH="${SCRIPT_DIR}/src:${PYTHONPATH:-}"

exec python3 -m cli "$@"
