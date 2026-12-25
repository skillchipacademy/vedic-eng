#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
python3 -m venv backend/.venv
python=backend/.venv/bin/python
if [[ "${BUILD_PYSWEPH:-0}" == 1 ]]; then
  SETUPTOOLS_SCM_PRETEND_VERSION_FOR_PYSWEPH=2.10.3.6 \
    "$python" -m pip install ./vendor/pysweph-2.10.3.6
fi
"$python" -m pip install -c backend/constraints.txt -r backend/requirements.txt
if [[ -d .git || -f .git ]] && [[ -z "${VITE_SOURCE_REVISION:-}" ]]; then
  VITE_SOURCE_REVISION=$(git rev-parse --verify HEAD)
  export VITE_SOURCE_REVISION
fi
cd frontend
npm ci
npm run build
cp ../THIRD_PARTY_NOTICES.md ../LICENSE dist/
mkdir -p dist/licenses
cp ../licenses/*.txt dist/licenses/
