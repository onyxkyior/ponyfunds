#!/bin/bash
# Pony Funds one-time setup for Mac. Double-click this file, or run  ./setup_mac.command  in a terminal.
cd "$(dirname "$0")" || exit 1
echo ""
echo "=== Pony Funds setup (Mac) ==="
if command -v uv >/dev/null 2>&1; then
  echo "Step 1 of 3: found uv. Making a private Python folder (.venv)..."
  uv venv .venv --python 3.12 --allow-existing || exit 1
  echo "Step 2 of 3: installing libraries..."
  uv pip install --python .venv/bin/python -r requirements.txt || exit 1
else
  PY=""
  for c in python3.13 python3.12 python3.11 python3; do
    if command -v $c >/dev/null 2>&1 && $c -c "import sys; sys.exit(0 if sys.version_info>=(3,11) else 1)"; then PY=$c; break; fi
  done
  if [ -z "$PY" ]; then
    echo "Python 3.11 or newer was not found. Install Python 3.12 from https://www.python.org/downloads/ (SETUP.md, step 1)."
    read -r -p "Press Enter to close." _; exit 1
  fi
  echo "Step 1 of 3: making a private Python folder (.venv)..."
  [ -x .venv/bin/python ] || $PY -m venv .venv || exit 1
  echo "Step 2 of 3: installing libraries (a few minutes the first time)..."
  .venv/bin/python -m pip install --upgrade pip >/dev/null
  .venv/bin/python -m pip install -r requirements.txt || exit 1
fi
echo "Step 3 of 3: creating the database and loading sample data..."
.venv/bin/python scripts/setup_local.py || { echo "Setup stopped. See 'If something goes wrong' in SETUP.md."; read -r -p "Press Enter to close." _; exit 1; }
echo "Done. Start the app any time with start_mac.command"
read -r -p "Press Enter to close." _
