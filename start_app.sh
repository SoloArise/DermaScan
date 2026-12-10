#!/usr/bin/env bash
# DermaScan - build the React frontend and serve everything from FastAPI on one port
set -e
ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT/frontend"
[ -d node_modules ] || npm install
npm run build
cd "$ROOT/backend"
echo "Open http://127.0.0.1:8000 in your browser (API docs: /docs)"
python -m uvicorn main:app --host 127.0.0.1 --port 8000
