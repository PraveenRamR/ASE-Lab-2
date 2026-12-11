#!/usr/bin/env bash
# The project's check runner. Always use this instead of calling pytest directly:
# it excludes the slow integration tests and runs the custom lint.
set -euo pipefail
cd "$(dirname "$0")"
python -m pytest -q -m "not slow" "$@"
python tools/lint.py src
echo "all checks passed"
