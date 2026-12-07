#!/bin/bash
# Starts Pony Funds. Double-click this file, or run ./start_mac.command in a terminal.
cd "$(dirname "$0")" || exit 1
[ -x .venv/bin/python ] || { echo "Run setup_mac.command first. See SETUP.md."; read -r -p "Press Enter to close." _; exit 1; }
echo "Starting Pony Funds at http://localhost:8501 (press Ctrl+C to stop it)"
.venv/bin/python -m streamlit run streamlit_app.py
