# Getting Offerline running on the Mac (for Claude Code)

Vahid is setting up Offerline on his MacBook. He isn't a developer: explain in plain English and give
short commands. Read `CLAUDE.md` first for the project itself.

## Where things should be

- Project: `~/Documents/offerline`, cloned with `gh repo clone vahidabbasov/offerline`.
- Keys: `~/Documents/offerline/.env`. It is not in Git on purpose. It needs these lines (values come
  from the `.env` on his Windows PC or his OneDrive):
  `ANTHROPIC_API_KEY`, `ADZUNA_APP_ID`, `ADZUNA_APP_KEY`, `USAJOBS_API_KEY`, `USAJOBS_EMAIL`
  (optional: `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, `SMTP_*`; see `.env.example`).
- Python environment: `~/Library/Application Support/Offerline/venv`, made by `run.command` or
  `check_ai.command` on first use.

## What has gone wrong so far

- He saw "no such file" errors. Files starting with a dot (`.env`, `.env.example`) are hidden in
  Finder (Cmd + Shift + . shows them). `ls -la` in the project showed both `.env` and `.env.example`
  exist.
- An older `check_ai.command` failed with "No such file or directory" if `run.command` had never run,
  because the Python environment didn't exist yet. The current version sets it up itself; run `git pull`
  if the copy is older.

## Steps to check, in order

1. `cd ~/Documents/offerline && git pull`: get the latest scripts.
2. `ls -la`: `.env`, `run.command`, `check_ai.command`, `app/` should be there.
3. `command -v python3 && python3 --version`: Python 3.10 or newer. If missing, he installs it from
   python.org.
4. Check `.env` has the key names above with values after `=` and no spaces or quotes. **Never print
   or repeat the key values back to him or into the chat**: check with
   `grep -c '=.' .env` or `sed 's/=.*/=<set>/' .env` instead.
   If TextEdit saved it as rich text (the file starts with `{\rtf`), recreate it as plain text
   (`nano .env`).
5. `sh check_ai.command`: should print OK for Claude, Adzuna and USAJOBS.
6. `sh run.command`: Offerline opens at http://127.0.0.1:8000. He signs up again (the Mac starts with an
   empty database; his PC's data is separate).

## Rules

- Never type, paste or handle his keys or passwords yourself. If a key is missing, tell him which line
  to fill in and let him paste it.
- `.claude/launch.json` points at the Windows Python. For the preview server on the Mac, use
  `~/Library/Application Support/Offerline/venv/bin/python` instead (don't commit that change; it
  would break the PC).
- Only run Offerline on one computer at a time if the folder also syncs through OneDrive.
