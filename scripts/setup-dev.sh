#!/usr/bin/env bash
# Installs the Python and web libraries. Safe to re-run.
set -euo pipefail
cd "$(dirname "$0")/.."

echo "== Python venv + backend libraries =="
[ -d .venv ] || python3 -m venv .venv
.venv/bin/pip install -q --upgrade pip
.venv/bin/pip install -q -r backend/requirements.txt
.venv/bin/python scripts/build_manifest.py

echo "== Web libraries =="
(cd web && npm install --no-audit --no-fund)

[ -f .env ] || { cp .env.example .env; echo "Created .env. Add your GEMINI_API_KEY and GEMINI_MODEL to it."; }
echo "Done. Next: scripts/setup-cluster.sh"
