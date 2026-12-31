#!/usr/bin/env bash
# Start the FastAPI backend on :8000 (loads ../.env via app settings).
set -euo pipefail
cd "$(dirname "$0")/../backend"

if [ ! -d .venv ]; then
  echo "Creating backend venv..."
  python3 -m venv .venv
  .venv/bin/pip install -r requirements.txt
fi

exec .venv/bin/uvicorn app.main:app --reload --port 8000
