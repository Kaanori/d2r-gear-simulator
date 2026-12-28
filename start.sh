#!/bin/sh
set -eu
cd "$(dirname "$0")"
if [ ! -x .venv/bin/python ]; then
    python3 -m venv .venv
fi
if ! .venv/bin/python -c 'import PyQt6.QtWidgets' 2>/dev/null; then
    .venv/bin/python -m pip install -r requirements.txt
fi
if command -v npm >/dev/null && [ ! -d node_modules/@d2runewizard/d2s ]; then
    npm ci --ignore-scripts --no-audit --no-fund || echo 'Save import was not installed. (Spielstandimport nicht installiert.)'
fi
exec .venv/bin/python figur.py "$@"
