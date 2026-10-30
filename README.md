# Offerline

Every application, one line to the offer.

Offerline is a job-search assistant for anyone looking for work, in any field. It keeps every application on one board, reads job postings from a link or pasted text, checks how well a job fits your CV, and writes one-page cover letters.

## Start it

Double-click **run.bat**. The first start takes about a minute while it installs what it needs. A browser tab opens at http://127.0.0.1:8000. Keep the black window open while you use Offerline; close it to stop.

On a Mac, open Terminal in this folder and run `sh run.command` (Python 3 from python.org is needed once). To start it by double-clicking instead, run `chmod +x run.command` once. Check the keys with `sh check_ai.command`.

Only run Offerline on one computer at a time when the folder syncs between them (OneDrive): the `data` folder holds a live database that shouldn't be written from two places at once.

You need Python 3.11 or newer. The `py` launcher that comes with Python is used to set things up.

## Owner setup (once)

Copy `.env.example` to `.env` and fill in:

- `ANTHROPIC_API_KEY`: turns on the AI features for everyone. Users never see or enter a key. Double-click `check_ai.bat` to test it; problems with the key print as `[Offerline AI]` lines in the server window.
- `GOOGLE_CLIENT_ID` and `GOOGLE_CLIENT_SECRET`: turn on "Continue with Google". Until then the button explains that Google sign-in isn't set up yet.
- `SMTP_*`: sends password reset emails. Until then, the reset email is printed in the server window.
- `ADZUNA_APP_ID`, `ADZUNA_APP_KEY`, `USAJOBS_API_KEY`, `USAJOBS_EMAIL`: turn on local job results (jobs near a city) on the Job Sources page. Both are free. Remote job results work without them.

## Using the app

1. Create an account with email and password, or with Google.
2. Add your CV on the **My CV** page (drop a PDF or Word file), or paste the text. Your name and contact details for letters go on **Profile**.
3. Click **+ Add job** and paste a job link or the job description.

## What's built

- Accounts: sign up and sign in with email and password or Google, sign out, forgot password (reset link by email, valid 60 minutes), change password, delete account with everything in it. Each person only ever sees their own jobs, CV and letters.
- Security: passwords stored as scrypt hashes, session cookies that scripts can't read, only hashes of session and reset tokens stored, sign-in locked for 15 minutes after 5 wrong passwords, password change or reset signs out other devices.
- Job board with five stages: Saved, Applied, Interview, Offer, Closed. Drag cards between them.
- Quick add from a link. When a site blocks reading (LinkedIn, Indeed and others) or the page needs sign-in, was removed, or isn't a job page, Offerline says why and asks for the pasted text instead.
- Follow-up reminders: jobs in Applied with no change after 7 days (adjustable per job) are flagged.
- AI fit check: score from 0 to 100, strengths, gaps, and what to put first.
- Cover letters: one page, three tones, quick edits (Shorter, More formal, Warmer), Word download.
- Free and Pro plans (a testing switch for now): Free gets 3 letters and 3 fit checks a week on Claude Haiku 5.5; Pro is unlimited up to 300 AI actions a month on Claude Sonnet 5.5.
- Every AI call's real cost is logged and shown in Settings (under "AI cost details"). Letters download as Word, PDF or plain text.

## Where things are

- `app/main.py`: web server and API
- `app/auth.py`: accounts, sessions, Google sign-in, password reset
- `app/mailer.py`: sends account emails
- `app/ai.py`: prompts and Claude API calls
- `app/fetch.py`: reading job links and explaining failures
- `app/documents.py`: reading CVs and writing Word files
- `app/static/`: the web page
- `data/offerline.db`: your jobs and letters (created on first start)
- `.env`: your secret settings (never share this file)
- The Python environment is installed in `%LOCALAPPDATA%\Offerline\venv`, outside OneDrive.
