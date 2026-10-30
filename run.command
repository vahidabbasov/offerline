#!/bin/sh
# Starts Offerline on a Mac (or Linux). In Terminal: sh run.command
# To start it by double-clicking instead, run this once first: chmod +x run.command
cd "$(dirname "$0")" || exit 1

# The Python environment lives outside the project folder so its thousands of files don't sync.
VENV="$HOME/Library/Application Support/Offerline/venv"
[ "$(uname)" = "Darwin" ] || VENV="$HOME/.local/share/offerline/venv"

if ! command -v python3 >/dev/null 2>&1; then
  echo "Python 3 isn't installed. Get it from https://www.python.org/downloads/ and run this again."
  exit 1
fi

if [ ! -x "$VENV/bin/python" ]; then
  echo "Setting up Offerline for the first time. This takes a minute..."
  mkdir -p "$(dirname "$VENV")"
  python3 -m venv "$VENV" || exit 1
fi

"$VENV/bin/python" -m pip install --quiet --disable-pip-version-check -r requirements.txt || exit 1

echo
echo "Offerline is running at http://127.0.0.1:8000"
echo "Keep this window open while you use it. Close it (or press Ctrl+C) to stop Offerline."
echo
(sleep 2; open http://127.0.0.1:8000 2>/dev/null || xdg-open http://127.0.0.1:8000 2>/dev/null) &
exec "$VENV/bin/python" -m uvicorn app.main:app --host 127.0.0.1 --port 8000
