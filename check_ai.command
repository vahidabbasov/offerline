#!/bin/sh
# Checks the keys in .env on a Mac (or Linux). In Terminal: sh check_ai.command
cd "$(dirname "$0")" || exit 1
VENV="$HOME/Library/Application Support/Offerline/venv"
[ "$(uname)" = "Darwin" ] || VENV="$HOME/.local/share/offerline/venv"

if [ ! -f .env ]; then
  echo "There's no .env file in $(pwd). Create it with: touch .env && open -e .env"
  exit 1
fi
if ! command -v python3 >/dev/null 2>&1; then
  echo "Python 3 isn't installed. Get it from https://www.python.org/downloads/ and run this again."
  exit 1
fi
# The same Python setup run.command uses; made here too, so the check works before the first start.
if [ ! -x "$VENV/bin/python" ]; then
  echo "Setting up Python for Offerline (first time only, about a minute)..."
  mkdir -p "$(dirname "$VENV")"
  python3 -m venv "$VENV" || exit 1
fi
"$VENV/bin/python" -m pip install --quiet --disable-pip-version-check -r requirements.txt || exit 1
"$VENV/bin/python" check_ai.py
