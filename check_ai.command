#!/bin/sh
# Checks the keys in .env on a Mac (or Linux). In Terminal: sh check_ai.command
# Run run.command once first, so the Python environment exists.
cd "$(dirname "$0")" || exit 1
VENV="$HOME/Library/Application Support/Offerline/venv"
[ "$(uname)" = "Darwin" ] || VENV="$HOME/.local/share/offerline/venv"
"$VENV/bin/python" check_ai.py
