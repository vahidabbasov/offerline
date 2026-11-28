# Offerline: notes for Claude

Offerline is a job search tracker for every kind of job seeker (nurses, cashiers, teachers, techs, office
workers), not only IT. People keep their applications on a board, check how well a job fits their CV,
get one-page cover letters, and find jobs on the Job Sources page. Tagline: "Every application, one line
to the offer." It runs locally for now; putting it online comes later.

## Working with Vahid (the owner)

- Not a developer. Explain in plain English: what changed, why, and what he needs to do. No jargon without a
  short explanation. Short commands he can copy.
- He gives feedback in batches after trying things in the browser. Fix every point, test it, then report
  what changed, what was tested, and anything not verified.
- He welcomes creative additions ("add anything that's needed"), but take things out when he says he
  doesn't like them. He chose to remove the CV page editor entirely: don't bring CV editing back.
- Never type or handle his API keys, passwords or logins. He pastes keys into `.env` himself and runs
  `check_ai.bat` (Windows) or `sh check_ai.command` (Mac) to test them.
- Test every change in the browser with a throwaway account (`something@example.test`, onboarded via
  `PUT /api/profile {"onboarded": true}`), then delete it with `POST /api/auth/delete`. Never touch his
  real accounts or data.
- Commit and push to GitHub (private repo `vahidabbasov/offerline`, branch `main`) when a piece of work is
  done, with a plain-English message.

## Running it

- Windows: `run.bat` (Python venv in `%LOCALAPPDATA%\Offerline\venv`, outside OneDrive).
- Mac/Linux: `sh run.command` (venv in `~/Library/Application Support/Offerline/venv`).
- App at http://127.0.0.1:8000. In Claude Code, `.claude/launch.json` starts it with `--reload` (the
  Windows Python path in it needs changing on a Mac).
- The project folder also syncs through OneDrive. Only run Offerline on one computer at a time: `data/`
  holds a live SQLite database.
- On Windows, PowerShell 5.1 mangles quotes passed to native programs and the Bash tool mangles backticks
  and apostrophes in heredocs: for multi-line Python edits, write a script file and run it.

## The live site (Render + Turso)

- Live at https://offerline-a8dk.onrender.com (offerline.onrender.com is someone else's app).
- Hosted on Render's Free plan (region Virginia), set up from `render.yaml` and the `Dockerfile`. Every push
  to `main` redeploys automatically. Keys are set in Render's dashboard, not in files. Free plan: sleeps after
  15 idle minutes (about a minute to wake), files are wiped on every restart, outgoing email is blocked.
- The database is kept in Turso Cloud (`OFFERLINE_DB=turso`, `TURSO_DATABASE_URL`, `TURSO_AUTH_TOKEN`, Free
  plan): `app/db.py` downloads it on start (`pyturso`'s `turso.sync`), shares one connection behind a lock,
  and pushes after every commit that wrote something. Keep slow work (AI calls, fetching links) outside
  `with db.connect()`, or every other request waits. On Turso the schema version is in a `schema_version`
  table (Turso Cloud doesn't allow setting `PRAGMA user_version`). `pyturso` has no Windows build, so it's
  skipped there; local computers always use the plain SQLite file. Never put the Turso lines in a local `.env`.
- On Render (`RENDER` is set): the Free/Pro switch is locked (`ALLOW_PLAN_SWITCH`), links use
  `RENDER_EXTERNAL_URL` unless `OFFERLINE_BASE_URL` is set, and AI stops for the day once the site spends
  `AI_DAILY_BUDGET_USD` (default $5). Sign-ups are open to everyone, limited per connection (10/hour,
  20/day).
- `/privacy` and `/terms` are plain-English pages (not legal advice); `OFFERLINE_CONTACT_EMAIL` shows a
  contact address on them.

## Stack and layout

Python 3.14 + FastAPI + SQLite, plain HTML/CSS/JS front end (no build step), Geist font.

- `app/main.py`: all API routes (jobs, letters, profile, CVs, search). Every query is scoped by `user_id`.
- `app/auth.py`: email/password (scrypt), sessions (hashed tokens, HttpOnly cookie), Google OAuth, reset
  emails, rate limits, account deletion.
- `app/db.py`: schema with `PRAGMA user_version` migrations (now version 7; a table on Turso). Add a new `if 0 < version < N`
  block for every schema change, and bump `SCHEMA_VERSION`.
- `app/ai.py`: Claude calls. Free plan: `claude-haiku-5-5`; Pro: `claude-sonnet-5-5` with server-side
  fallback. Fit check (JSON schema), cover letters (3 tones, only facts from the CV), quick edits.
  Key problems are logged as `[Offerline AI]` in the server window; users see a neutral message.
- `app/fetch.py`: reads a job link (JSON-LD, page text, Workday/Greenhouse/Lever/Ashby/SmartRecruiters
  feeds, iCIMS). Detects anti-bot walls (Radware, Cloudflare, Incapsula...) and asks people to paste the
  text; never tries to get past CAPTCHAs. LinkedIn/Indeed/Glassdoor/ZipRecruiter/Monster block apps.
- `app/extract.py`: no-AI guesses for company, pay, location, work type.
- `app/jobsearch.py`: Job Sources search. Remote: Remotive, Remote OK, Jobicy (no keys). Local: Adzuna
  (`ADZUNA_APP_ID/KEY`, results cached 6 h because the free allowance is small) and USAJOBS
  (`USAJOBS_API_KEY/EMAIL`). Merges, dedupes, scores by keywords, filters by miles. Adzuna's guessed pay is
  flagged `salary_estimate` and sorts after real pay.
- `app/geo/`: US places from GeoNames' ZIP list (CC BY 4.0, credited on the page): suggestions as you
  type, coordinates, miles.
- `app/documents.py`: CV text extraction; cover letters as Word, PDF and text, styled by the profile's
  letter design (font, accent, alignment, size, header and date on/off).
- `app/cvdoc.py`: CV structure only for "Download as PDF" of Word/text CVs. Uploaded PDFs download as-is.
- `app/static/`: `index.html`, `app.js` (all views), `styles.css` (tokens + dark mode via
  `data-theme`), `sites.js` (the job site list), `auth.*` (sign-in pages).

## Product decisions so far

- Plans: Free 3 letters + 3 fit checks a week (Haiku). Pro $12/month with a 300 AI-action monthly cap
  (Sonnet). Quick edits don't count. Job Hunt Pass $29 for 3 months is planned. The plan switch in Settings
  is a testing toggle until payments exist.
- Pages: Board, Cover letters, Job Sources, My CV (several CVs, one main CV the AI uses), Profile (details,
  state, work eligibility, clearance, relocation, letter design with live preview), Settings (plan,
  theme, password behind a Change button, delete account). Account menu on the avatar. First-time setup
  wizard after sign-up. Keyboard shortcuts (`?`).
- Rewrites of a letter (Shorter / More formal / Warmer) ask first and offer Undo.
- Brand: blue `#3B5BDB` for actions, gold `#F5B33F` only for wins, a stage color per board column.

## Still to do (owner setup and roadmap)

- Owner setup not done yet: Turso and Render accounts and first deploy, SMTP for reset emails (needed for real users),
  Google sign-in keys (with the live redirect URL), Adzuna account activation.
- Roadmap: resume tailoring, follow-up and thank-you emails, interview prep, company snapshot, weekly
  summary email and goal, browser extension, forwarding job emails, shift/clearance filters, referral
  reward, payments (Stripe), "Create a CV" (from scratch, not editing uploads), putting the site online.
