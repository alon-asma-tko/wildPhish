#!/usr/bin/env bash
# Start the React/Vite dev server on :5173 (proxies /api -> :8000).
set -euo pipefail
cd "$(dirname "$0")/../frontend"

if [ ! -d node_modules ]; then
  echo "Installing frontend deps..."
  npm install
fi

exec npm run dev
