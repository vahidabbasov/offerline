"""Accounts: email and password, Sign in with Google, sessions, password reset and account deletion."""

import base64
import hashlib
import hmac
import json
import os
import re
import secrets
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import defaultdict
from datetime import datetime, timedelta

from fastapi import APIRouter, HTTPException, Request, Response
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, Field

from . import db, mailer

SESSION_COOKIE = "offerline_session"
STATE_COOKIE = "offerline_google_state"
SESSION_DAYS = 30
RESET_MINUTES = 60
EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

GOOGLE_AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"

router = APIRouter()


# ---------- passwords and sessions ----------

def hash_password(password: str) -> str:
    salt = os.urandom(16)
    digest = hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1, dklen=32)
    return f"scrypt${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored: str | None) -> bool:
    if not stored or not stored.startswith("scrypt$"):
        return False
    _, salt, expected = stored.split("$")
    digest = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=2**14, r=8, p=1, dklen=32)
    return hmac.compare_digest(digest.hex(), expected)


def check_new_password(password: str, email: str = "", name: str = "") -> None:
    if len(password) < 8:
        raise HTTPException(400, "Use a password with at least 8 characters.")
    if password.lower() in (email.lower(), name.lower()) or len(set(password)) < 4:
        raise HTTPException(400, "That password is too easy to guess. Try a longer one, or a short phrase.")


def _token_hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def start_session(conn, response: Response, request: Request, user_id: int) -> None:
    token = secrets.token_urlsafe(32)
    expires = datetime.now() + timedelta(days=SESSION_DAYS)
    conn.execute(
        "INSERT INTO sessions (token_hash, user_id, created_at, expires_at) VALUES (?, ?, ?, ?)",
        (_token_hash(token), user_id, db.now(), expires.isoformat(timespec="seconds")),
    )
    conn.execute("UPDATE users SET last_login_at = ? WHERE id = ?", (db.now(), user_id))
    response.set_cookie(
        SESSION_COOKIE, token, max_age=SESSION_DAYS * 86400, httponly=True,
        samesite="lax", secure=request.url.scheme == "https",
    )


def user_from_request(request: Request) -> dict | None:
    token = request.cookies.get(SESSION_COOKIE)
    if not token:
        return None
    with db.connect() as conn:
        row = conn.execute(
            "SELECT users.* FROM sessions JOIN users ON users.id = sessions.user_id "
            "WHERE sessions.token_hash = ? AND sessions.expires_at > ?",
            (_token_hash(token), db.now()),
        ).fetchone()
    return dict(row) if row else None


def current_user(request: Request) -> dict:
    """FastAPI dependency for every private endpoint."""
    user = user_from_request(request)
    if not user:
        raise HTTPException(401, "Please sign in.")
    return user


def create_user(conn, email: str, name: str, password_hash: str | None = None, google_sub: str | None = None) -> int:
    stamp = db.now()
    cursor = conn.execute(
        "INSERT INTO users (email, password_hash, google_sub, name, created_at) VALUES (?, ?, ?, ?, ?)",
        (email, password_hash, google_sub, name, stamp),
    )
    conn.execute(
        "INSERT INTO profile (user_id, name, email, updated_at) VALUES (?, ?, ?, ?)",
        (cursor.lastrowid, name, email, stamp),
    )
    return cursor.lastrowid


def base_url() -> str:
    # Render sets RENDER_EXTERNAL_URL to the site's address, so links in emails work without extra setup.
    url = os.environ.get("OFFERLINE_BASE_URL") or os.environ.get("RENDER_EXTERNAL_URL") or "http://127.0.0.1:8000"
    return url.rstrip("/")


# ---------- slowing down guessing and email spam ----------

_attempts: dict[str, list[float]] = defaultdict(list)


def _limit(key: str, max_attempts: int, seconds: int, message: str) -> None:
    recent = [t for t in _attempts[key] if time.time() - t < seconds]
    _attempts[key] = recent
    if len(recent) >= max_attempts:
        raise HTTPException(429, message)


def _client(request: Request) -> str:
    return request.client.host if request.client else ""


# ---------- email and password ----------

class SignUpIn(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    email: str = Field(..., max_length=200)
    password: str = Field(..., max_length=200)


class SignInIn(BaseModel):
    email: str = Field(..., max_length=200)
    password: str = Field(..., max_length=200)


def _clean_email(email: str) -> str:
    email = email.strip().lower()
    if not EMAIL.match(email):
        raise HTTPException(400, "Enter a valid email address, like name@example.com.")
    return email


@router.post("/api/auth/signup", status_code=201)
def sign_up(body: SignUpIn, request: Request, response: Response):
    email = _clean_email(body.email)
    name = body.name.strip()
    if not name:
        raise HTTPException(400, "Enter your name.")
    check_new_password(body.password, email, name)
    _limit(f"signup|{_client(request)}", 10, 3600, "Too many new accounts from this device. Try again in an hour.")
    _limit(f"signup-day|{_client(request)}", 20, 86400, "Too many new accounts from this device today. Try again tomorrow.")
    with db.connect() as conn:
        existing = conn.execute("SELECT password_hash FROM users WHERE email = ?", (email,)).fetchone()
        if existing:
            hint = "Sign in instead." if existing["password_hash"] else "Use Continue with Google to sign in."
            raise HTTPException(409, f"An account with this email already exists. {hint}")
        user_id = create_user(conn, email, name, password_hash=hash_password(body.password))
        start_session(conn, response, request, user_id)
    _attempts[f"signup|{_client(request)}"].append(time.time())
    _attempts[f"signup-day|{_client(request)}"].append(time.time())
    return {"ok": True}


@router.post("/api/auth/signin")
def sign_in(body: SignInIn, request: Request, response: Response):
    email = body.email.strip().lower()
    key = f"signin|{email}|{_client(request)}"
    _limit(key, 5, 900, "Too many sign-in attempts. Wait 15 minutes, or reset your password.")
    with db.connect() as conn:
        user = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        if user and not user["password_hash"] and user["google_sub"]:
            raise HTTPException(400, "This account uses Google. Click Continue with Google to sign in.")
        if not user or not verify_password(body.password, user["password_hash"]):
            _attempts[key].append(time.time())
            raise HTTPException(401, "Email or password is incorrect.")
        _attempts.pop(key, None)
        start_session(conn, response, request, user["id"])
    return {"ok": True}


@router.post("/api/auth/signout")
def sign_out(request: Request, response: Response):
    token = request.cookies.get(SESSION_COOKIE)
    if token:
        with db.connect() as conn:
            conn.execute("DELETE FROM sessions WHERE token_hash = ?", (_token_hash(token),))
    response.delete_cookie(SESSION_COOKIE)
    return {"ok": True}


@router.get("/api/auth/me")
def me(request: Request):
    user = current_user(request)
    return {
        "id": user["id"],
        "email": user["email"],
        "name": user["name"],
        "has_password": bool(user["password_hash"]),
        "google": bool(user["google_sub"]),
    }


@router.get("/api/auth/providers")
def providers():
    return {"google": google_configured(), "email": mailer.ready()}


# ---------- forgot and change password ----------

class ForgotIn(BaseModel):
    email: str = Field(..., max_length=200)


@router.post("/api/auth/forgot")
def forgot_password(body: ForgotIn, request: Request):
    email = _clean_email(body.email)
    key = f"forgot|{email}"
    _limit(key, 3, 3600, "We've already sent several reset emails. Check your inbox and spam folder, or try again in an hour.")
    _attempts[key].append(time.time())
    with db.connect() as conn:
        user = conn.execute("SELECT id, name FROM users WHERE email = ?", (email,)).fetchone()
        if user:
            token = secrets.token_urlsafe(32)
            expires = datetime.now() + timedelta(minutes=RESET_MINUTES)
            conn.execute(
                "INSERT INTO password_resets (token_hash, user_id, expires_at) VALUES (?, ?, ?)",
                (_token_hash(token), user["id"], expires.isoformat(timespec="seconds")),
            )
            mailer.send(
                email,
                "Reset your Offerline password",
                f"Hi {user['name'] or 'there'},\n\n"
                f"Someone asked to reset the password for your Offerline account. To choose a new one, open this link:\n\n"
                f"{base_url()}/reset?token={token}\n\n"
                f"The link works for {RESET_MINUTES} minutes. If you didn't ask for this, you can ignore this email.\n\nOfferline",
            )
    # Same answer whether or not the account exists, so this can't be used to check who has an account.
    return {"ok": True}


class ResetIn(BaseModel):
    token: str = Field(..., max_length=200)
    password: str = Field(..., max_length=200)


@router.post("/api/auth/reset")
def reset_password(body: ResetIn, request: Request, response: Response):
    with db.connect() as conn:
        row = conn.execute(
            "SELECT users.* FROM password_resets JOIN users ON users.id = password_resets.user_id "
            "WHERE password_resets.token_hash = ? AND password_resets.expires_at > ?",
            (_token_hash(body.token), db.now()),
        ).fetchone()
        if not row:
            raise HTTPException(400, "This reset link has expired or was already used. Ask for a new one.")
        check_new_password(body.password, row["email"], row["name"])
        conn.execute("UPDATE users SET password_hash = ? WHERE id = ?", (hash_password(body.password), row["id"]))
        conn.execute("DELETE FROM password_resets WHERE user_id = ?", (row["id"],))
        conn.execute("DELETE FROM sessions WHERE user_id = ?", (row["id"],))  # Sign out everywhere else.
        start_session(conn, response, request, row["id"])
    return {"ok": True}


class ChangePasswordIn(BaseModel):
    current_password: str = Field("", max_length=200)
    new_password: str = Field(..., max_length=200)


@router.post("/api/auth/password")
def change_password(body: ChangePasswordIn, request: Request, response: Response):
    user = current_user(request)
    if user["password_hash"] and not verify_password(body.current_password, user["password_hash"]):
        raise HTTPException(400, "Your current password is incorrect.")
    check_new_password(body.new_password, user["email"], user["name"])
    with db.connect() as conn:
        conn.execute("UPDATE users SET password_hash = ? WHERE id = ?", (hash_password(body.new_password), user["id"]))
        conn.execute("DELETE FROM sessions WHERE user_id = ?", (user["id"],))
        start_session(conn, response, request, user["id"])
    return {"ok": True}


class DeleteAccountIn(BaseModel):
    confirm: str = Field(..., max_length=200)


@router.post("/api/auth/delete")
def delete_account(body: DeleteAccountIn, request: Request, response: Response):
    user = current_user(request)
    if body.confirm.strip().lower() != user["email"]:
        raise HTTPException(400, "Type your email address exactly to confirm.")
    with db.connect() as conn:
        conn.execute("DELETE FROM users WHERE id = ?", (user["id"],))  # Jobs, letters, CV and sessions go with it.
    response.delete_cookie(SESSION_COOKIE)
    return {"ok": True}


# ---------- Sign in with Google ----------

def google_configured() -> bool:
    return bool(os.environ.get("GOOGLE_CLIENT_ID") and os.environ.get("GOOGLE_CLIENT_SECRET"))


def _fail(reason: str) -> RedirectResponse:
    return RedirectResponse(f"/signin?error={reason}", status_code=303)


@router.get("/auth/google/start")
def google_start(request: Request):
    if not google_configured():
        return _fail("google_not_set_up")
    state = secrets.token_urlsafe(24)
    params = {
        "client_id": os.environ["GOOGLE_CLIENT_ID"],
        "redirect_uri": f"{base_url()}/auth/google/callback",
        "response_type": "code",
        "scope": "openid email profile",
        "state": state,
        "prompt": "select_account",
    }
    response = RedirectResponse(f"{GOOGLE_AUTH_URL}?{urllib.parse.urlencode(params)}", status_code=303)
    response.set_cookie(STATE_COOKIE, state, max_age=600, httponly=True, samesite="lax", secure=request.url.scheme == "https")
    return response


@router.get("/auth/google/callback")
def google_callback(request: Request, code: str = "", state: str = "", error: str = ""):
    if error:
        return _fail("google_cancelled")
    expected = request.cookies.get(STATE_COOKIE)
    if not code or not expected or not hmac.compare_digest(state, expected):
        return _fail("google_failed")

    try:
        claims = _exchange_code(code)
    except (urllib.error.URLError, ValueError, KeyError, TimeoutError):
        return _fail("google_failed")
    if not claims.get("email_verified"):
        return _fail("google_unverified")

    email, sub = claims["email"].lower(), claims["sub"]
    name = claims.get("name") or email.split("@")[0]
    response = RedirectResponse("/", status_code=303)
    response.delete_cookie(STATE_COOKIE)
    with db.connect() as conn:
        user = conn.execute("SELECT id FROM users WHERE google_sub = ?", (sub,)).fetchone()
        if not user:
            user = conn.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone()
            if user:
                # Google has verified this email, so it's safe to link it to the existing account.
                conn.execute("UPDATE users SET google_sub = ? WHERE id = ?", (sub, user["id"]))
        user_id = user["id"] if user else create_user(conn, email, name, google_sub=sub)
        start_session(conn, response, request, user_id)
    return response


def _exchange_code(code: str) -> dict:
    """Swap the one-time code for Google's ID token. The token comes straight from Google
    over HTTPS, so its claims can be read without checking the signature (OpenID Connect 3.1.3.7)."""
    data = urllib.parse.urlencode({
        "code": code,
        "client_id": os.environ["GOOGLE_CLIENT_ID"],
        "client_secret": os.environ["GOOGLE_CLIENT_SECRET"],
        "redirect_uri": f"{base_url()}/auth/google/callback",
        "grant_type": "authorization_code",
    }).encode()
    request = urllib.request.Request(GOOGLE_TOKEN_URL, data=data, headers={"Content-Type": "application/x-www-form-urlencoded"})
    with urllib.request.urlopen(request, timeout=15) as response:
        tokens = json.load(response)
    payload = tokens["id_token"].split(".")[1]
    claims = json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4)))
    if claims.get("aud") != os.environ["GOOGLE_CLIENT_ID"]:
        raise ValueError("ID token is for a different app")
    if claims.get("iss") not in ("https://accounts.google.com", "accounts.google.com"):
        raise ValueError("ID token isn't from Google")
    return claims
