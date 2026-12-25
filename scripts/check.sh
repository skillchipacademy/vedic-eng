#!/usr/bin/env bash
# Runs all Phase 1 checks on Linux/macOS.  Usage: ./scripts/check.sh
set -euo pipefail
root="$(cd "$(dirname "$0")/.." && pwd)"

echo "== Backend tests =="
cd "$root/backend"
.venv/bin/python -m ruff check .
.venv/bin/python -m pytest

echo "== Frontend checks =="
cd "$root/frontend"
npm run typecheck
npm test
npm run build

echo "All checks passed."
