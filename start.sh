#!/usr/bin/env bash
# Starts ReelForge at http://localhost:7860 and opens your browser. Options: PORT=8080 ./start.sh   ./start.sh --no-browser
set -euo pipefail
cd "$(dirname "$0")"
[ -x .venv/bin/python ] || { echo "ReelForge is not installed yet. Run ./install.sh first."; exit 1; }
export PYTHONUTF8=1 PYTHONIOENCODING=utf-8
exec .venv/bin/python app/server.py "$@"
