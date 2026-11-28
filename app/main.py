"""Offerline web server. Run with:  python -m uvicorn app.main:app"""

import json
import os
import re
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Annotated

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, File, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, JSONResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

from . import ai, auth, db, geo, jobsearch  # noqa: E402  (needs the .env values loaded first)
from .documents import DocumentError, extract_resume_text, letter_docx, letter_pdf, letter_txt  # noqa: E402
from .cvdoc import cv_pdf, html_from_text, html_from_upload  # noqa: E402
from .extract import guess_fields  # noqa: E402
from .fetch import LinkError, fetch_job  # noqa: E402

STATIC = Path(__file__).resolve().parent / "static"
db.init()

FREE_WEEKLY = {"fit": 3, "letter": 3}
# The most the whole site may spend on AI in one day, in US dollars. 0 turns the cap off.
AI_DAILY_BUDGET = float(os.environ.get("AI_DAILY_BUDGET_USD") or 5)
# The Free/Pro switch in Settings is for testing. On the live site (Render) it stays off until payments exist.
PLAN_SWITCH = os.environ.get("ALLOW_PLAN_SWITCH", "0" if os.environ.get("RENDER") else "1") == "1"
PRO_MONTHLY_CAP = 300
LIMIT_NAMES = {"fit": "fit checks", "letter": "cover letters"}

app = FastAPI(title="Offerline")
app.mount("/static", StaticFiles(directory=STATIC), name="static")
app.include_router(auth.router)
User = Depends(auth.current_user)


@app.middleware("http")
async def no_stale_pages(request, call_next):
    # Make the browser check for a newer page and script on every load, so updates show up at once.
    response = await call_next(request)
    if not request.url.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-cache"
    # Basic protections: no framing by other sites, no guessing file types, no leaking full URLs.
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    if request.url.scheme == "https":
        response.headers["Strict-Transport-Security"] = "max-age=31536000"
    return response


@app.get("/healthz")
def health():
    """Render checks this to know the site is up."""
    with db.connect() as conn:
        conn.execute("SELECT 1")
    return {"ok": True}


@app.exception_handler(ai.AIError)
def ai_error(_, e: ai.AIError):
    return JSONResponse({"detail": e.message}, status_code=e.status)


# ---------- pages ----------

@app.get("/")
def index(request: Request):
    if not auth.user_from_request(request):
        return RedirectResponse("/signin", status_code=303)
    return FileResponse(STATIC / "index.html")


@app.get("/signin")
@app.get("/signup")
@app.get("/forgot")
def auth_page(request: Request):
    if auth.user_from_request(request):
        return RedirectResponse("/", status_code=303)
    return FileResponse(STATIC / "auth.html")


@app.get("/reset")
def reset_page():
    return FileResponse(STATIC / "auth.html")


LEGAL_UPDATED = "November 12, 2026"


@app.get("/privacy")
@app.get("/terms")
def legal_page(request: Request):
    contact = os.environ.get("OFFERLINE_CONTACT_EMAIL", "").strip()
    how = (f'Email <a href="mailto:{contact}">{contact}</a>.' if contact
           else "Use the Delete account option in Settings to remove your data, or reach the site owner through the sign-in page.")
    page = (STATIC / f"{request.url.path.strip('/')}.html").read_text(encoding="utf-8")
    return Response(page.replace("{{UPDATED}}", LEGAL_UPDATED).replace("{{CONTACT}}", how), media_type="text/html")


# ---------- helpers ----------

def week_start(moment: datetime | None = None) -> datetime:
    moment = moment or datetime.now()
    return (moment - timedelta(days=moment.weekday())).replace(hour=0, minute=0, second=0, microsecond=0)


def month_start() -> datetime:
    return datetime.now().replace(day=1, hour=0, minute=0, second=0, microsecond=0)


def get_profile(conn, user_id: int) -> dict:
    profile = dict(conn.execute("SELECT * FROM profile WHERE user_id = ?", (user_id,)).fetchone())
    try:
        saved = json.loads(profile["letter_style"] or "{}")
    except ValueError:
        saved = {}
    profile["letter_style"] = {**LetterStyle().model_dump(), **saved}
    profile["relocate"] = bool(profile["relocate"])
    profile["onboarded"] = bool(profile["onboarded"])
    profile["favorite_sites"] = json.loads(profile["favorite_sites"] or "[]")
    return profile


def get_job_row(conn, user_id: int, job_id: int) -> dict:
    row = conn.execute("SELECT * FROM jobs WHERE id = ? AND user_id = ?", (job_id, user_id)).fetchone()
    if not row:
        raise HTTPException(404, "This job doesn't exist anymore.")
    return dict(row)


def job_out(job: dict) -> dict:
    job = dict(job)
    job.pop("user_id", None)
    job["fit"] = json.loads(job.pop("fit_json")) if job.get("fit_json") else None
    changed = datetime.fromisoformat(job["status_changed_at"])
    job["days_in_status"] = (datetime.now() - changed).days
    job["follow_up_due"] = job["status"] == "applied" and job["days_in_status"] >= job["follow_up_days"]
    return job


def usage_summary(conn, user_id: int, plan: str) -> dict:
    week, month = week_start().isoformat(), month_start().isoformat()
    counts = dict(conn.execute(
        "SELECT kind, COUNT(*) FROM ai_usage WHERE user_id = ? AND counted = 1 AND created_at >= ? GROUP BY kind",
        (user_id, week),
    ).fetchall())
    month_actions = conn.execute(
        "SELECT COUNT(*) FROM ai_usage WHERE user_id = ? AND counted = 1 AND created_at >= ?", (user_id, month)
    ).fetchone()[0]
    month_cost = conn.execute(
        "SELECT COALESCE(SUM(cost_usd), 0) FROM ai_usage WHERE user_id = ? AND created_at >= ?", (user_id, month)
    ).fetchone()[0]
    calls = conn.execute(
        "SELECT kind, model, COUNT(*) AS calls, ROUND(AVG(cost_usd), 5) AS avg_cost FROM ai_usage "
        "WHERE user_id = ? GROUP BY kind, model ORDER BY kind",
        (user_id,),
    ).fetchall()
    return {
        "plan": plan,
        "week_used": {kind: counts.get(kind, 0) for kind in FREE_WEEKLY},
        "week_limits": FREE_WEEKLY if plan == "free" else None,
        "resets": (week_start() + timedelta(days=7)).strftime("%A"),
        "month_actions": month_actions,
        "month_cap": PRO_MONTHLY_CAP if plan == "pro" else None,
        "month_cost_usd": round(month_cost, 4),
        "average_cost": [dict(r) for r in calls],
    }


def check_budget(conn) -> None:
    """Stops AI calls for the day once the whole site has spent AI_DAILY_BUDGET."""
    if not AI_DAILY_BUDGET:
        return
    spent = conn.execute(
        "SELECT COALESCE(SUM(cost_usd), 0) FROM ai_usage WHERE created_at >= ?", (datetime.now().strftime("%Y-%m-%d"),)
    ).fetchone()[0]
    if spent >= AI_DAILY_BUDGET:
        print(f"[Offerline AI] Today's AI budget of ${AI_DAILY_BUDGET:.2f} is used up (${spent:.2f}). "
              "Raise AI_DAILY_BUDGET_USD to allow more.", flush=True)
        raise HTTPException(503, "AI features are resting for today because of high demand. Please try again tomorrow.")


def check_limit(conn, user_id: int, plan: str, kind: str) -> None:
    check_budget(conn)
    usage = usage_summary(conn, user_id, plan)
    if plan == "free" and usage["week_used"][kind] >= FREE_WEEKLY[kind]:
        raise HTTPException(
            429,
            f"You've used your {FREE_WEEKLY[kind]} free {LIMIT_NAMES[kind]} this week. "
            f"They reset on {usage['resets']}. Upgrade to Pro for unlimited {LIMIT_NAMES[kind]}.",
        )
    if plan == "pro" and usage["month_actions"] >= PRO_MONTHLY_CAP:
        raise HTTPException(429, f"You've reached this month's fair-use limit of {PRO_MONTHLY_CAP} AI actions.")


def log_usage(conn, user_id: int, kind: str, counted: bool, usage: dict) -> None:
    conn.execute(
        "INSERT INTO ai_usage (user_id, kind, counted, model, input_tokens, output_tokens, cache_read_tokens, cost_usd, created_at) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (user_id, kind, int(counted), usage["model"], usage["input_tokens"], usage["output_tokens"],
         usage["cache_read_tokens"], usage["cost_usd"], db.now()),
    )


def require_resume(profile: dict) -> None:
    if len(profile["resume_text"].strip()) < 100:
        raise HTTPException(400, "Add your CV first on the My CV page, so the AI knows your experience.")


# ---------- status and profile ----------

class LetterStyle(BaseModel):
    """How the top of a downloaded letter looks."""
    font: str = Field("modern", pattern="^(classic|modern|clean)$")
    accent: str = Field("#3B5BDB", pattern="^#[0-9A-Fa-f]{6}$")
    layout: str = Field("left", pattern="^(left|center)$")
    size: float = Field(11, ge=10, le=12.5)
    show_header: bool = True
    show_date: bool = True
    show_headline: bool = True
    show_rule: bool = True
    show_extras: bool = True


class ProfileIn(BaseModel):
    name: str | None = Field(None, max_length=120)
    email: str | None = Field(None, max_length=200)
    phone: str | None = Field(None, max_length=60)
    city: str | None = Field(None, max_length=120)
    headline: str | None = Field(None, max_length=120)
    linkedin: str | None = Field(None, max_length=300)
    # A small square photo, resized in the browser before upload.
    avatar: str | None = Field(None, max_length=400_000, pattern=r"^(data:image/(png|jpeg|webp);base64,[A-Za-z0-9+/=]+)?$")
    avatar_color: str | None = Field(None, pattern="^(#[0-9A-Fa-f]{6})?$")
    plan: str | None = Field(None, pattern="^(free|pro)$")
    state: str | None = Field(None, max_length=40)
    work_auth: str | None = Field(None, pattern="^(|citizen|green_card|authorized)$")
    clearance: str | None = Field(None, pattern="^(|Public Trust|Secret|Top Secret|TS/SCI)$")
    relocate: bool | None = None
    letter_style: LetterStyle | None = None
    onboarded: bool | None = None
    favorite_sites: list[Annotated[str, Field(pattern="^[a-z0-9]{1,30}$")]] | None = Field(None, max_length=60)


@app.get("/api/status")
def status(user=User):
    with db.connect() as conn:
        profile = get_profile(conn, user["id"])
        return {
            "user": {
                "name": user["name"],
                "email": user["email"],
                "avatar": profile["avatar"],
                "avatar_color": profile["avatar_color"],
                "headline": profile["headline"],
                "onboarded": profile["onboarded"],
            },
            "ai_available": ai.is_configured(),
            "plan_switch": PLAN_SWITCH,
            "has_resume": len(profile["resume_text"].strip()) >= 100,
            "usage": usage_summary(conn, user["id"], profile["plan"]),
        }


SAMPLE_LETTER = """Dear Hiring Manager,

This is a sample letter, so you can see how the top of your cover letters will look. Your real letters are written for each job from your CV and the job description.

The name, contact details and work eligibility above come from your Profile. You can change the font, the accent color, the alignment and the text size there at any time, and every letter you download afterwards uses the new design.

Sincerely,
{name}"""


@app.get("/api/profile/sample.pdf")
def sample_letter(user=User):
    with db.connect() as conn:
        profile = get_profile(conn, user["id"])
    body = SAMPLE_LETTER.format(name=profile["name"] or user["name"] or "Your name")
    return Response(letter_pdf(profile, body), media_type="application/pdf",
                    headers={"Content-Disposition": 'inline; filename="Sample-letter.pdf"'})


@app.get("/api/profile")
def read_profile(user=User):
    with db.connect() as conn:
        return get_profile(conn, user["id"])


@app.put("/api/profile")
def update_profile(body: ProfileIn, user=User):
    changes = body.model_dump(exclude_none=True)
    if "plan" in changes and not PLAN_SWITCH:
        raise HTTPException(403, "Pro is coming soon. Payments aren't open yet.")
    if "favorite_sites" in changes:
        changes["favorite_sites"] = json.dumps(list(dict.fromkeys(changes["favorite_sites"])))
    if "letter_style" in changes:
        changes["letter_style"] = json.dumps(changes["letter_style"])
    for flag in ("relocate", "onboarded"):
        if flag in changes:
            changes[flag] = int(changes[flag])
    with db.connect() as conn:
        if changes:
            sets = ", ".join(f"{key} = ?" for key in changes)
            conn.execute(f"UPDATE profile SET {sets}, updated_at = ? WHERE user_id = ?", (*changes.values(), db.now(), user["id"]))
        if changes.get("name"):
            conn.execute("UPDATE users SET name = ? WHERE id = ?", (changes["name"], user["id"]))
        return get_profile(conn, user["id"])


# ---------- CVs ----------

MAX_RESUMES = 10
RESUME_FIELDS = "id, name, filename, length(file_data) AS file_size, text, is_main, created_at, updated_at"


def list_resumes(conn, user_id: int) -> list[dict]:
    rows = conn.execute(
        f"SELECT {RESUME_FIELDS} FROM resumes WHERE user_id = ? ORDER BY is_main DESC, updated_at DESC", (user_id,)
    ).fetchall()
    return [{**dict(r), "is_main": bool(r["is_main"])} for r in rows]


def get_resume(conn, user_id: int, resume_id: int) -> dict:
    row = conn.execute("SELECT * FROM resumes WHERE id = ? AND user_id = ?", (resume_id, user_id)).fetchone()
    if not row:
        raise HTTPException(404, "This CV doesn't exist anymore.")
    return dict(row)


def sync_main_resume(conn, user_id: int) -> None:
    """Copies the main CV into the profile, which is what the AI reads. Picks a new main one if needed."""
    main = conn.execute("SELECT id, text, filename, name FROM resumes WHERE user_id = ? AND is_main = 1", (user_id,)).fetchone()
    if not main:
        main = conn.execute("SELECT id, text, filename, name FROM resumes WHERE user_id = ? ORDER BY updated_at DESC LIMIT 1", (user_id,)).fetchone()
        if main:
            conn.execute("UPDATE resumes SET is_main = 1 WHERE id = ?", (main["id"],))
    conn.execute(
        "UPDATE profile SET resume_text = ?, resume_filename = ?, updated_at = ? WHERE user_id = ?",
        (main["text"] if main else "", (main["filename"] or main["name"]) if main else "", db.now(), user_id),
    )


def add_resume(conn, user_id: int, name: str, filename: str, data: bytes | None, text: str, html: str) -> None:
    count = conn.execute("SELECT COUNT(*) FROM resumes WHERE user_id = ?", (user_id,)).fetchone()[0]
    if count >= MAX_RESUMES:
        raise HTTPException(400, f"You can keep up to {MAX_RESUMES} CVs. Delete one you no longer use first.")
    stamp = db.now()
    conn.execute(
        "INSERT INTO resumes (user_id, name, filename, file_data, text, html, is_main, created_at, updated_at) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (user_id, name[:80] or "My CV", filename, data, text, html, 1 if count == 0 else 0, stamp, stamp),
    )
    sync_main_resume(conn, user_id)


@app.get("/api/resumes")
def resumes(user=User):
    with db.connect() as conn:
        return list_resumes(conn, user["id"])


@app.post("/api/resumes", status_code=201)
async def upload_resume(file: UploadFile = File(...), user=User):
    data = await file.read()
    if len(data) > 10_000_000:
        raise HTTPException(400, "This file is larger than 10 MB. Upload a smaller version of your CV.")
    filename = Path(file.filename or "CV").name
    try:
        text = extract_resume_text(filename, data)
    except DocumentError as e:
        raise HTTPException(400, str(e)) from e
    with db.connect() as conn:
        add_resume(conn, user["id"], Path(filename).stem.replace("_", " "), filename, data, text,
                   html_from_upload(filename, data, text))
        return list_resumes(conn, user["id"])


class ResumeText(BaseModel):
    name: str = Field("Pasted CV", max_length=80)
    text: str = Field(..., min_length=100, max_length=30_000)


@app.post("/api/resumes/text", status_code=201)
def paste_resume(body: ResumeText, user=User):
    with db.connect() as conn:
        add_resume(conn, user["id"], body.name.strip(), "", None, body.text.strip(), html_from_text(body.text.strip()))
        return list_resumes(conn, user["id"])


def resume_page(conn, resume: dict) -> str:
    """A CV's structure (name, sections, bullets), used to lay out its PDF. Built once, then kept."""
    if resume["html"]:
        return resume["html"]
    if resume["file_data"]:
        html = html_from_upload(resume["filename"], resume["file_data"], resume["text"])
    else:
        html = html_from_text(resume["text"])
    conn.execute("UPDATE resumes SET html = ? WHERE id = ?", (html, resume["id"]))
    return html


@app.post("/api/resumes/{resume_id}/main")
def make_main_resume(resume_id: int, user=User):
    with db.connect() as conn:
        get_resume(conn, user["id"], resume_id)
        conn.execute("UPDATE resumes SET is_main = (id = ?) WHERE user_id = ?", (resume_id, user["id"]))
        sync_main_resume(conn, user["id"])
        return list_resumes(conn, user["id"])


@app.delete("/api/resumes/{resume_id}")
def delete_resume(resume_id: int, user=User):
    with db.connect() as conn:
        get_resume(conn, user["id"], resume_id)
        conn.execute("DELETE FROM resumes WHERE id = ?", (resume_id,))
        sync_main_resume(conn, user["id"])
        return list_resumes(conn, user["id"])


RESUME_TYPES = {
    ".pdf": "application/pdf",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ".txt": "text/plain; charset=utf-8",
    ".md": "text/plain; charset=utf-8",
}


@app.get("/api/resumes/{resume_id}/pdf")
def download_resume_pdf(resume_id: int, user=User):
    with db.connect() as conn:
        resume = get_resume(conn, user["id"], resume_id)
        # An uploaded PDF comes back as it is; Word and text CVs are laid out as a clean PDF.
        if resume["file_data"] and resume["filename"].lower().endswith(".pdf"):
            data = resume["file_data"]
        else:
            data = cv_pdf(resume_page(conn, resume))
    safe = re.sub(r"[^A-Za-z0-9._-]+", "-", resume["name"]).strip("-") or "CV"
    return Response(data, media_type="application/pdf", headers={"Content-Disposition": f'attachment; filename="{safe}.pdf"'})


@app.get("/api/resumes/{resume_id}/file")
def download_resume(resume_id: int, user=User):
    with db.connect() as conn:
        resume = get_resume(conn, user["id"], resume_id)
    if resume["file_data"]:
        filename, data = resume["filename"], resume["file_data"]
    else:
        filename, data = f"{resume['name']}.txt", resume["text"].encode("utf-8")
    safe = re.sub(r"[^A-Za-z0-9._-]+", "-", filename).strip("-") or "CV.txt"
    return Response(
        data,
        media_type=RESUME_TYPES.get(Path(safe).suffix.lower(), "application/octet-stream"),
        headers={"Content-Disposition": f'attachment; filename="{safe}"'},
    )


# ---------- job search ----------

SEARCH_LIMIT = 20  # searches per user per minute; each one calls several outside services
_search_times: dict[int, list[float]] = {}


@app.get("/api/places")
def places(q: str = "", user=User):
    return geo.suggest(q[:60])


@app.get("/api/search/jobs")
def search_jobs(q: str = "", place: str = "", radius: int = 25, mode: str = "both", user=User):
    now = time.time()
    recent = [t for t in _search_times.get(user["id"], []) if now - t < 60]
    if len(recent) >= SEARCH_LIMIT:
        raise HTTPException(429, "That's a lot of searches in a minute. Wait a moment and try again.")
    _search_times[user["id"]] = recent + [now]
    if mode not in ("near", "remote", "both"):
        mode = "both"
    if not q.strip() and mode != "near":
        raise HTTPException(400, "Type a job title or a few keywords to search.")
    if mode == "near" and not place.strip():
        raise HTTPException(400, "Pick a city, state or ZIP code to search near.")
    result = jobsearch.search(q[:80], place[:80], max(5, min(radius, 200)), mode)
    result["local_ready"] = jobsearch.adzuna_ready() or jobsearch.usajobs_ready()
    return result


class SearchSave(BaseModel):
    title: str = Field(..., max_length=200)
    company: str = Field("", max_length=200)
    location: str = Field("", max_length=200)
    salary: str = Field("", max_length=120)
    url: str = Field(..., max_length=2000, pattern=r"^https?://")
    snippet: str = Field("", max_length=2000)
    remote: bool = False
    source_name: str = Field("", max_length=40)


@app.post("/api/search/save", status_code=201)
def save_search_result(body: SearchSave, user=User):
    """Adds a search result to the board, with the full description when the posting can be read."""
    with db.connect() as conn:
        existing = conn.execute("SELECT id FROM jobs WHERE user_id = ? AND url = ?", (user["id"], body.url)).fetchone()
        if existing:
            return JSONResponse({"detail": "This job is already on your board.", "id": existing["id"]}, status_code=409)
    description = body.snippet
    try:
        page = fetch_job(body.url)
        if len(page["description"]) > len(description):
            description = page["description"]
    except LinkError:
        pass  # the short summary from the search is still useful; the person can paste more later
    fields = {
        "title": body.title, "company": body.company, "location": body.location, "salary": body.salary,
        "work_type": "Remote" if body.remote else "", "url": body.url, "description": description,
        "notes": f"Found on {body.source_name} through Offerline search." if body.source_name else "",
    }
    guesses = guess_fields(description, title_hint=body.title)
    for key in ("work_type", "salary", "location"):
        if not fields[key] and guesses.get(key):
            fields[key] = guesses[key]
    with db.connect() as conn:
        return insert_job(conn, user["id"], fields)


# ---------- jobs ----------

class JobIn(BaseModel):
    title: str | None = Field(None, max_length=200)
    company: str | None = Field(None, max_length=200)
    location: str | None = Field(None, max_length=200)
    work_type: str | None = Field(None, max_length=40)
    salary: str | None = Field(None, max_length=120)
    url: str | None = Field(None, max_length=2000)
    description: str | None = Field(None, max_length=30_000)
    notes: str | None = Field(None, max_length=10_000)
    contact: str | None = Field(None, max_length=200)
    status: str | None = Field(None, pattern="^(saved|applied|interview|offer|closed)$")
    follow_up_days: int | None = Field(None, ge=1, le=60)


class ImportIn(BaseModel):
    url: str = Field("", max_length=2000)
    text: str = Field("", max_length=30_000)


@app.get("/api/jobs")
def list_jobs(user=User):
    with db.connect() as conn:
        rows = conn.execute("SELECT * FROM jobs WHERE user_id = ? ORDER BY updated_at DESC", (user["id"],)).fetchall()
        return [job_out(dict(r)) for r in rows]


@app.get("/api/jobs/{job_id}")
def read_job(job_id: int, user=User):
    with db.connect() as conn:
        job = job_out(get_job_row(conn, user["id"], job_id))
        job["letters"] = [dict(r) for r in conn.execute(
            "SELECT * FROM letters WHERE job_id = ? ORDER BY created_at DESC", (job_id,)
        ).fetchall()]
        return job


def insert_job(conn, user_id: int, fields: dict) -> dict:
    stamp = db.now()
    fields = {key: (value or "") for key, value in fields.items() if key in JobIn.model_fields and key != "status"}
    fields["title"] = fields.get("title") or "Untitled job"
    columns = "user_id, " + ", ".join(fields) + ", status, created_at, updated_at, status_changed_at"
    marks = "?, " + ", ".join("?" for _ in fields) + ", 'saved', ?, ?, ?"
    cursor = conn.execute(
        f"INSERT INTO jobs ({columns}) VALUES ({marks})", (user_id, *fields.values(), stamp, stamp, stamp)
    )
    return job_out(get_job_row(conn, user_id, cursor.lastrowid))


@app.post("/api/jobs", status_code=201)
def create_job(body: JobIn, user=User):
    with db.connect() as conn:
        return insert_job(conn, user["id"], body.model_dump(exclude_none=True))


@app.post("/api/jobs/import", status_code=201)
def import_job(body: ImportIn, user=User):
    """Add a job from a link, from pasted text, or both (the text wins when the link fails)."""
    url, text = body.url.strip(), body.text.strip()
    if not url and not text:
        raise HTTPException(400, "Paste a job link or the job description.")

    if text:
        job = {"url": url, "description": text, "needs_fields": True, "title": ""}
    else:
        try:
            job = fetch_job(url)
        except LinkError as e:
            return JSONResponse({"detail": e.message, "code": e.code}, status_code=422)

    # Free, instant guesses first; they fill whatever the page's own data left empty.
    guesses = guess_fields(job["description"], title_hint=job.get("title", ""))
    for key, value in guesses.items():
        if value and not job.get(key):
            job[key] = value

    # AI calls happen outside "with db.connect()": on the live site the database is shared and takes turns.
    usage = None
    if job.pop("needs_fields") and ai.is_configured():
        try:
            with db.connect() as conn:
                check_budget(conn)
            fields, usage = ai.read_job_fields(job["description"])
            job.update({k: v for k, v in fields.items() if v})  # The AI reads better, so it wins.
        except (ai.AIError, ValueError, HTTPException):
            pass  # The guesses above still stand, and the user can edit any field.
    with db.connect() as conn:
        if usage:
            log_usage(conn, user["id"], "read_fields", False, usage)
        return insert_job(conn, user["id"], job)


@app.patch("/api/jobs/{job_id}")
def update_job(job_id: int, body: JobIn, user=User):
    changes = body.model_dump(exclude_none=True)
    with db.connect() as conn:
        job = get_job_row(conn, user["id"], job_id)
        stamp = db.now()
        if "status" in changes and changes["status"] != job["status"]:
            changes["status_changed_at"] = stamp
            # Reaching an interview or offer means the person applied, even if they skipped the Applied column.
            if changes["status"] in ("applied", "interview", "offer") and not job["applied_at"]:
                changes["applied_at"] = stamp
        if "description" in changes and changes["description"] != job["description"]:
            changes["fit_json"] = None
            changes["fit_score"] = None
        changes["updated_at"] = stamp
        sets = ", ".join(f"{key} = ?" for key in changes)
        conn.execute(f"UPDATE jobs SET {sets} WHERE id = ? AND user_id = ?", (*changes.values(), job_id, user["id"]))
        return job_out(get_job_row(conn, user["id"], job_id))


@app.delete("/api/jobs/{job_id}", status_code=204)
def delete_job(job_id: int, user=User):
    with db.connect() as conn:
        get_job_row(conn, user["id"], job_id)
        conn.execute("DELETE FROM jobs WHERE id = ? AND user_id = ?", (job_id, user["id"]))
    return Response(status_code=204)


@app.get("/api/stats")
def stats(user=User):
    with db.connect() as conn:
        uid = user["id"]
        applied_week = conn.execute(
            "SELECT COUNT(*) FROM jobs WHERE user_id = ? AND applied_at >= ?", (uid, week_start().isoformat())
        ).fetchone()[0]
        applied_total = conn.execute("SELECT COUNT(*) FROM jobs WHERE user_id = ? AND applied_at IS NOT NULL", (uid,)).fetchone()[0]
        replies = conn.execute(
            "SELECT COUNT(*) FROM jobs WHERE user_id = ? AND applied_at IS NOT NULL AND status IN ('interview', 'offer')", (uid,)
        ).fetchone()[0]
        jobs = [job_out(dict(r)) for r in conn.execute("SELECT * FROM jobs WHERE user_id = ?", (uid,)).fetchall()]
        return {
            "applied_this_week": applied_week,
            "reply_rate": round(100 * replies / applied_total) if applied_total else None,
            "follow_ups_due": sum(1 for j in jobs if j["follow_up_due"]),
        }


# ---------- AI features ----------

@app.post("/api/jobs/{job_id}/fit")
def run_fit_check(job_id: int, user=User):
    with db.connect() as conn:
        profile = get_profile(conn, user["id"])
        require_resume(profile)
        job = get_job_row(conn, user["id"], job_id)
        if len(job["description"].strip()) < 100:
            raise HTTPException(400, "Add the job description first, so there's something to compare your CV with.")
        check_limit(conn, user["id"], profile["plan"], "fit")
    result, usage = ai.fit_check(profile, job)
    with db.connect() as conn:
        log_usage(conn, user["id"], "fit", True, usage)
        conn.execute(
            "UPDATE jobs SET fit_score = ?, fit_json = ?, updated_at = ? WHERE id = ?",
            (result["score"], json.dumps(result), db.now(), job_id),
        )
        return job_out(get_job_row(conn, user["id"], job_id))


class LetterIn(BaseModel):
    tone: str = Field("professional", pattern="^(professional|warm|direct)$")


@app.post("/api/jobs/{job_id}/letters", status_code=201)
def write_letter(job_id: int, body: LetterIn, user=User):
    with db.connect() as conn:
        profile = get_profile(conn, user["id"])
        require_resume(profile)
        job = job_out(get_job_row(conn, user["id"], job_id))
        if len(job["description"].strip()) < 100:
            raise HTTPException(400, "Add the job description first, so the letter can be written for this job.")
        check_limit(conn, user["id"], profile["plan"], "letter")
    text, usage = ai.cover_letter(profile, job, body.tone)
    with db.connect() as conn:
        get_job_row(conn, user["id"], job_id)  # Still there?
        log_usage(conn, user["id"], "letter", True, usage)
        stamp = db.now()
        cursor = conn.execute(
            "INSERT INTO letters (job_id, tone, body, model, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?)",
            (job_id, body.tone, text, usage["model"], stamp, stamp),
        )
        return dict(conn.execute("SELECT * FROM letters WHERE id = ?", (cursor.lastrowid,)).fetchone())


@app.get("/api/letters")
def list_letters(user=User):
    with db.connect() as conn:
        rows = conn.execute(
            "SELECT letters.id, letters.job_id, letters.tone, letters.body, letters.created_at, letters.updated_at, "
            "jobs.title, jobs.company FROM letters JOIN jobs ON jobs.id = letters.job_id "
            "WHERE jobs.user_id = ? ORDER BY letters.updated_at DESC",
            (user["id"],),
        ).fetchall()
        return [dict(r) for r in rows]


def get_letter(conn, user_id: int, letter_id: int) -> dict:
    row = conn.execute(
        "SELECT letters.* FROM letters JOIN jobs ON jobs.id = letters.job_id WHERE letters.id = ? AND jobs.user_id = ?",
        (letter_id, user_id),
    ).fetchone()
    if not row:
        raise HTTPException(404, "This letter doesn't exist anymore.")
    return dict(row)


class LetterEdit(BaseModel):
    body: str = Field(..., min_length=1, max_length=20_000)


@app.put("/api/letters/{letter_id}")
def edit_letter(letter_id: int, body: LetterEdit, user=User):
    with db.connect() as conn:
        get_letter(conn, user["id"], letter_id)
        conn.execute("UPDATE letters SET body = ?, updated_at = ? WHERE id = ?", (body.body, db.now(), letter_id))
        return get_letter(conn, user["id"], letter_id)


class ReviseIn(BaseModel):
    change: str = Field(..., pattern="^(shorter|formal|warmer)$")


@app.post("/api/letters/{letter_id}/revise")
def revise_letter(letter_id: int, body: ReviseIn, user=User):
    """Quick edits use the cheap model and don't count toward limits."""
    with db.connect() as conn:
        letter = get_letter(conn, user["id"], letter_id)
        check_budget(conn)
    text, usage = ai.revise_letter(letter["body"], body.change)
    with db.connect() as conn:
        get_letter(conn, user["id"], letter_id)  # Still there?
        log_usage(conn, user["id"], "revise", False, usage)
        conn.execute("UPDATE letters SET body = ?, updated_at = ? WHERE id = ?", (text, db.now(), letter_id))
        return get_letter(conn, user["id"], letter_id)


@app.delete("/api/letters/{letter_id}", status_code=204)
def delete_letter(letter_id: int, user=User):
    with db.connect() as conn:
        get_letter(conn, user["id"], letter_id)
        conn.execute("DELETE FROM letters WHERE id = ?", (letter_id,))
    return Response(status_code=204)


LETTER_FORMATS = {
    "docx": (letter_docx, "application/vnd.openxmlformats-officedocument.wordprocessingml.document"),
    "pdf": (letter_pdf, "application/pdf"),
    "txt": (letter_txt, "text/plain; charset=utf-8"),
}


@app.get("/api/letters/{letter_id}/{fmt}")
def download_letter(letter_id: int, fmt: str, user=User):
    if fmt not in LETTER_FORMATS:
        raise HTTPException(404, "Choose Word, PDF or text.")
    with db.connect() as conn:
        letter = get_letter(conn, user["id"], letter_id)
        job = get_job_row(conn, user["id"], letter["job_id"])
        profile = get_profile(conn, user["id"])
    owner = profile["name"] or ""
    name = re.sub(r"[^A-Za-z0-9]+", "-", f"{owner} Cover letter {job['company'] or job['title']}").strip("-")
    build, media_type = LETTER_FORMATS[fmt]
    return Response(
        build(profile, letter["body"]),
        media_type=media_type,
        headers={"Content-Disposition": f'attachment; filename="{name}.{fmt}"'},
    )
