"""SQLite storage for Offerline. Every job, CV and letter belongs to one user account."""

import os
import sqlite3
import threading
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
# On a server the database lives on a persistent disk; OFFERLINE_DATA_DIR points there.
DB_PATH = Path(os.environ.get("OFFERLINE_DATA_DIR") or ROOT / "data") / "offerline.db"

# On the live site (OFFERLINE_DB=turso) the database file is a copy that is pushed to Turso Cloud after every
# change, and downloaded again when the server starts. Free hosting wipes its files on every restart, so this
# is what keeps accounts. Everywhere else it's a plain SQLite file.
USE_TURSO = os.environ.get("OFFERLINE_DB") == "turso"

STATUSES = ("saved", "applied", "interview", "offer", "closed")
SCHEMA_VERSION = 7

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY,
    email TEXT NOT NULL UNIQUE,
    password_hash TEXT,
    google_sub TEXT UNIQUE,
    name TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    last_login_at TEXT
);

-- Only a hash of each session token is stored, so a copied database can't be used to sign in.
CREATE TABLE IF NOT EXISTS sessions (
    token_hash TEXT PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    created_at TEXT NOT NULL,
    expires_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS password_resets (
    token_hash TEXT PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    expires_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS profile (
    user_id INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    name TEXT NOT NULL DEFAULT '',
    email TEXT NOT NULL DEFAULT '',
    phone TEXT NOT NULL DEFAULT '',
    city TEXT NOT NULL DEFAULT '',
    headline TEXT NOT NULL DEFAULT '',
    linkedin TEXT NOT NULL DEFAULT '',
    avatar TEXT NOT NULL DEFAULT '',
    avatar_color TEXT NOT NULL DEFAULT '',
    resume_text TEXT NOT NULL DEFAULT '',
    resume_filename TEXT NOT NULL DEFAULT '',
    plan TEXT NOT NULL DEFAULT 'free',
    state TEXT NOT NULL DEFAULT '',
    work_auth TEXT NOT NULL DEFAULT '',
    clearance TEXT NOT NULL DEFAULT '',
    relocate INTEGER NOT NULL DEFAULT 0,
    letter_style TEXT NOT NULL DEFAULT '',
    onboarded INTEGER NOT NULL DEFAULT 0,
    favorite_sites TEXT NOT NULL DEFAULT '[]',
    updated_at TEXT
);

-- People can keep several CVs. The main one is copied into profile.resume_text,
-- which is what fit checks and cover letters read.
CREATE TABLE IF NOT EXISTS resumes (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    filename TEXT NOT NULL DEFAULT '',
    file_data BLOB,
    text TEXT NOT NULL,
    html TEXT NOT NULL DEFAULT '',
    is_main INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS resumes_user ON resumes(user_id);

CREATE TABLE IF NOT EXISTS jobs (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    title TEXT NOT NULL,
    company TEXT NOT NULL DEFAULT '',
    location TEXT NOT NULL DEFAULT '',
    work_type TEXT NOT NULL DEFAULT '',
    salary TEXT NOT NULL DEFAULT '',
    url TEXT NOT NULL DEFAULT '',
    description TEXT NOT NULL DEFAULT '',
    notes TEXT NOT NULL DEFAULT '',
    contact TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'saved',
    follow_up_days INTEGER NOT NULL DEFAULT 7,
    fit_score INTEGER,
    fit_json TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    status_changed_at TEXT NOT NULL,
    applied_at TEXT
);
CREATE INDEX IF NOT EXISTS jobs_user ON jobs(user_id);

CREATE TABLE IF NOT EXISTS letters (
    id INTEGER PRIMARY KEY,
    job_id INTEGER NOT NULL REFERENCES jobs(id) ON DELETE CASCADE,
    tone TEXT NOT NULL,
    body TEXT NOT NULL,
    model TEXT NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

-- Every AI call is logged with its real token counts and cost, so pricing
-- decisions are based on measured numbers rather than estimates.
CREATE TABLE IF NOT EXISTS ai_usage (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    kind TEXT NOT NULL,
    counted INTEGER NOT NULL,
    model TEXT NOT NULL,
    input_tokens INTEGER NOT NULL,
    output_tokens INTEGER NOT NULL,
    cache_read_tokens INTEGER NOT NULL,
    cost_usd REAL NOT NULL,
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS ai_usage_user ON ai_usage(user_id, created_at);
"""


def now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def init() -> None:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with connect() as conn:
        version = get_version(conn)
        old_profile = conn.execute("SELECT 1 FROM pragma_table_info('profile') WHERE name = 'id'").fetchone()
        if version == 0 and old_profile:
            # The first version had no accounts and only ever held test data.
            conn.executescript(
                "DROP TABLE IF EXISTS letters; DROP TABLE IF EXISTS ai_usage; "
                "DROP TABLE IF EXISTS jobs; DROP TABLE IF EXISTS profile;"
            )
        conn.executescript(SCHEMA)
        if 0 < version < 3:
            # Version 3: profile page fields and avatars. Also strips tags that early quick edits left in letters.
            have = {r[1] for r in conn.execute("PRAGMA table_info(profile)")}
            for column in ("headline", "linkedin", "avatar", "avatar_color"):
                if column not in have:
                    conn.execute(f"ALTER TABLE profile ADD COLUMN {column} TEXT NOT NULL DEFAULT ''")
            conn.execute("UPDATE letters SET body = trim(replace(replace(body, '<letter>', ''), '</letter>', '')) WHERE body LIKE '%<letter>%'")
        if 0 < version < 4:
            # Version 4: several CVs per person, state, work authorization and letter design.
            have = {r[1] for r in conn.execute("PRAGMA table_info(profile)")}
            for column, kind in (("state", "TEXT NOT NULL DEFAULT ''"), ("work_auth", "TEXT NOT NULL DEFAULT ''"),
                                 ("clearance", "TEXT NOT NULL DEFAULT ''"), ("relocate", "INTEGER NOT NULL DEFAULT 0"),
                                 ("letter_style", "TEXT NOT NULL DEFAULT ''")):
                if column not in have:
                    conn.execute(f"ALTER TABLE profile ADD COLUMN {column} {kind}")
            conn.execute(
                "INSERT INTO resumes (user_id, name, filename, text, is_main, created_at, updated_at) "
                "SELECT user_id, 'My CV', resume_filename, resume_text, 1, coalesce(updated_at, ?), coalesce(updated_at, ?) FROM profile "
                "WHERE length(trim(resume_text)) > 0 AND user_id NOT IN (SELECT user_id FROM resumes)",
                (now(), now()),
            )
        if 0 < version < 5:
            # Version 5: first-time setup. Everyone sees it once, existing accounts included.
            have = {r[1] for r in conn.execute("PRAGMA table_info(profile)")}
            if "onboarded" not in have:
                conn.execute("ALTER TABLE profile ADD COLUMN onboarded INTEGER NOT NULL DEFAULT 0")
        if 0 < version < 6:
            # Version 6: CVs are editable pages. Older CVs get their page built the first time they're opened.
            if "html" not in {r[1] for r in conn.execute("PRAGMA table_info(resumes)")}:
                conn.execute("ALTER TABLE resumes ADD COLUMN html TEXT NOT NULL DEFAULT ''")
        if 0 < version < 7:
            # Version 7: favorite job sites on the Job Sources page.
            if "favorite_sites" not in {r[1] for r in conn.execute("PRAGMA table_info(profile)")}:
                conn.execute("ALTER TABLE profile ADD COLUMN favorite_sites TEXT NOT NULL DEFAULT '[]'")
        set_version(conn, SCHEMA_VERSION)
    if USE_TURSO:
        push(_shared)  # The schema itself, the first time.


# Turso Cloud doesn't allow changing PRAGMA user_version, so there the version lives in a small table.
def get_version(conn) -> int:
    if not USE_TURSO:
        return conn.execute("PRAGMA user_version").fetchone()[0]
    if not conn.execute("SELECT 1 FROM sqlite_master WHERE name = 'schema_version'").fetchone():
        return 0
    row = conn.execute("SELECT version FROM schema_version").fetchone()
    return row[0] if row else 0


def set_version(conn, version: int) -> None:
    if not USE_TURSO:
        conn.execute(f"PRAGMA user_version = {version}")
        return
    conn.execute("CREATE TABLE IF NOT EXISTS schema_version (version INTEGER NOT NULL)")
    conn.execute("DELETE FROM schema_version")
    conn.execute("INSERT INTO schema_version (version) VALUES (?)", (version,))


# ---------- Turso (live site) ----------

_shared = None  # One connection for the whole server: Turso's sync keeps track of changes per connection.
_lock = threading.Lock()  # Requests take turns using it. Slow AI calls happen outside, so turns are short.


def _open_turso():
    import turso
    import turso.sync

    url, token = os.environ.get("TURSO_DATABASE_URL", "").strip(), os.environ.get("TURSO_AUTH_TOKEN", "").strip()
    if not url or not token:
        raise RuntimeError("[Offerline DB] OFFERLINE_DB is turso, but TURSO_DATABASE_URL or TURSO_AUTH_TOKEN is empty.")
    # On a fresh server the local file is empty, so this downloads the whole database from Turso first.
    conn = turso.sync.connect(str(DB_PATH), remote_url=url, auth_token=token)
    conn.row_factory = turso.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def push(conn) -> None:
    """Sends saved changes to Turso. If it fails, they stay in the local file and go with the next push."""
    try:
        conn.push()
    except Exception as e:  # noqa: BLE001  (any network or Turso problem)
        print(f"[Offerline DB] Couldn't send changes to Turso yet: {e}", flush=True)


@contextmanager
def _turso_connect():
    global _shared
    with _lock:
        if _shared is None:
            _shared = _open_turso()
        conn = _shared
        try:
            yield conn
            wrote = conn.in_transaction
            conn.commit()
        except BaseException:
            conn.rollback()  # The connection is shared, so half-done changes must not linger.
            raise
        if wrote:
            push(conn)


@contextmanager
def connect():
    if USE_TURSO:
        with _turso_connect() as conn:
            yield conn
        return
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()
