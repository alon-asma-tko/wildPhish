#!/usr/bin/env bash
# Start backend (:8000) and frontend dev server (:5173) together.
# Ctrl-C stops both.
set -euo pipefail
cd "$(dirname "$0")"

./start-backend.sh &
BACKEND_PID=$!
trap 'kill $BACKEND_PID 2>/dev/null' EXIT

./start-frontend.sh
