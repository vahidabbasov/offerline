"""Searches several job sources at once and returns one merged, scored list.

Remote job boards (Remotive, Remote OK, Jobicy) work without setup. Local jobs near a place come
from Adzuna and USAJOBS, which need free keys in .env. Each source's terms ask that results link
back to the original posting and name the source, which every result does.
"""

import hashlib
import html as html_lib
import json
import os
import re
import socket
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone

from . import geo

USER_AGENT = "Offerline/1.0 (job search tracker)"
TIMEOUT = 12
CACHE_SECONDS = 600
ADZUNA_CACHE_SECONDS = 6 * 3600
STOPWORDS = {"a", "an", "and", "the", "of", "for", "in", "at", "to", "or", "with", "job", "jobs"}

_cache: dict = {}


class SourceError(Exception):
    pass


def _get(url: str, headers: dict | None = None):
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json", **(headers or {})})
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
            return json.loads(response.read(8_000_000).decode("utf-8", errors="replace"))
    except urllib.error.HTTPError as e:
        raise SourceError(f"HTTP {e.code}") from e
    except (urllib.error.URLError, socket.timeout, TimeoutError, ConnectionError, ValueError) as e:
        raise SourceError(type(e).__name__) from e


def _cached(key: str, seconds: int, fetch):
    hit = _cache.get(key)
    if hit and time.time() - hit[0] < seconds:
        return hit[1]
    value = fetch()
    _cache[key] = (time.time(), value)
    if len(_cache) > 500:
        for old in sorted(_cache, key=lambda k: _cache[k][0])[:100]:
            _cache.pop(old, None)
    return value


def _plain(text: str, limit: int = 320) -> str:
    text = re.sub(r"<[^>]+>", " ", html_lib.unescape(text or ""))
    text = re.sub(r"\s+", " ", text).strip()
    return text if len(text) <= limit else text[:limit].rsplit(" ", 1)[0] + "…"


def _iso(value) -> str:
    """Dates arrive in many shapes; everything leaves as an ISO date-time in UTC, or empty."""
    if not value:
        return ""
    if isinstance(value, (int, float)):
        return datetime.fromtimestamp(value, timezone.utc).isoformat(timespec="seconds")
    text = str(value).strip().replace("Z", "+00:00")
    for fmt in (None, "%Y-%m-%d %H:%M:%S", "%Y-%m-%d"):
        try:
            dt = datetime.fromisoformat(text) if fmt is None else datetime.strptime(text, fmt)
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            return dt.astimezone(timezone.utc).isoformat(timespec="seconds")
        except ValueError:
            continue
    return ""


def _money(low, high, per: str = "year") -> tuple[str, float | None]:
    """A readable pay range and a yearly number for sorting."""
    try:
        low = float(low) if low not in (None, "", 0, "0") else None
        high = float(high) if high not in (None, "", 0, "0") else None
    except (TypeError, ValueError):
        return "", None
    if not low and not high:
        return "", None
    hourly = per in ("hour", "PH")
    fmt = (lambda v: f"${v:,.2f}".replace(".00", "")) if hourly else (lambda v: f"${v / 1000:,.0f}k" if v >= 1000 else f"${v:,.0f}")
    text = f"{fmt(low)} – {fmt(high)}" if low and high and low != high else fmt(low or high)
    text += " an hour" if hourly else " a year"
    yearly = (high or low) * (2080 if hourly else 1)
    return text, yearly


def _remote_where(text) -> str:
    """Remote jobs often hire only in some places; say so plainly: "Remote · USA"."""
    text = _plain(text or "", 80)
    if not text or text.lower() in ("remote", "anywhere", "worldwide", "anywhere in the world"):
        return "Remote · Worldwide" if text.lower() in ("worldwide", "anywhere", "anywhere in the world") else "Remote"
    return text if text.lower().startswith("remote") else f"Remote · {text}"


def _job(source, name, title, company, location, url, posted="", snippet="", salary=("", None), remote=False, lat=None, lon=None,
         salary_estimate=False) -> dict:
    url = url or ""
    return {
        "id": hashlib.sha1(f"{source}|{url}|{title}".encode()).hexdigest()[:16],
        "source": source,
        "source_name": name,
        "title": _plain(title, 160),
        "company": _plain(company, 120),
        "location": _plain(location, 120),
        "remote": remote,
        "url": url,
        "posted": _iso(posted),
        "snippet": _plain(snippet),
        "salary": salary[0],
        "salary_year": salary[1],
        "salary_estimate": salary_estimate,
        "lat": lat,
        "lon": lon,
    }


# ---------- sources ----------

def remotive(q: str, **_):
    data = _cached(f"remotive|{q}", CACHE_SECONDS, lambda: _get(
        "https://remotive.com/api/remote-jobs?" + urllib.parse.urlencode({"search": q, "limit": 100})))
    return [_job("remotive", "Remotive", j.get("title"), j.get("company_name"), _remote_where(j.get("candidate_required_location")),
                 j.get("url"), j.get("publication_date"), j.get("description"), (j.get("salary") or "", None), remote=True)
            for j in data.get("jobs", [])]


def remoteok(q: str, **_):
    # Remote OK's feed is its latest jobs; matching against the search happens in scoring.
    data = _cached("remoteok", 1800, lambda: _get("https://remoteok.com/api"))
    jobs = []
    for j in data[1:] if isinstance(data, list) else []:
        if not isinstance(j, dict) or not j.get("position"):
            continue
        jobs.append(_job("remoteok", "Remote OK", j.get("position"), j.get("company"), _remote_where(j.get("location")),
                         j.get("url"), j.get("date") or j.get("epoch"), j.get("description"),
                         _money(j.get("salary_min"), j.get("salary_max")), remote=True))
    return jobs


def jobicy(q: str, **_):
    data = _cached(f"jobicy|{q}", CACHE_SECONDS, lambda: _get(
        "https://jobicy.com/api/v2/remote-jobs?" + urllib.parse.urlencode({"count": 50, **({"tag": q} if q else {})})))
    out = []
    for j in data.get("jobs", []):
        pay = _money(j.get("annualSalaryMin"), j.get("annualSalaryMax")) if j.get("annualSalaryMin") else ("", None)
        out.append(_job("jobicy", "Jobicy", j.get("jobTitle"), j.get("companyName"), _remote_where(j.get("jobGeo")),
                        j.get("url"), j.get("pubDate"), j.get("jobExcerpt"), pay, remote=True))
    return out


def adzuna_ready() -> bool:
    return bool(os.environ.get("ADZUNA_APP_ID") and os.environ.get("ADZUNA_APP_KEY"))


def adzuna(q: str, place: str = "", radius: int = 25, remote_only: bool = False, **_):
    if not adzuna_ready():
        raise SourceError("needs_key")
    params = {
        "app_id": os.environ["ADZUNA_APP_ID"], "app_key": os.environ["ADZUNA_APP_KEY"],
        "results_per_page": 50, "what": (q + " remote").strip() if remote_only else q, "sort_by": "relevance",
    }
    if place and not remote_only:
        params["where"] = place
        params["distance"] = max(1, round(radius * 1.609))  # Adzuna measures in kilometers
    key = "adzuna|" + "|".join(f"{k}={v}" for k, v in params.items() if k not in ("app_id", "app_key"))
    # Adzuna counts every call against a small monthly allowance, so the same search is reused for 6 hours.
    data = _cached(key, ADZUNA_CACHE_SECONDS, lambda: _get("https://api.adzuna.com/v1/api/jobs/us/search/1?" + urllib.parse.urlencode(params)))
    out = []
    for j in data.get("results", []):
        text = f"{j.get('title', '')} {j.get('description', '')}".lower()
        pay = _money(j.get("salary_min"), j.get("salary_max"))
        # Adzuna guesses pay when the posting doesn't list it; those guesses are marked as estimates.
        estimate = bool(pay[0]) and str(j.get("salary_is_predicted")) == "1"
        out.append(_job("adzuna", "Adzuna", j.get("title"), (j.get("company") or {}).get("display_name"),
                        _adzuna_place(j.get("location") or {}), j.get("redirect_url"), j.get("created"),
                        j.get("description"), pay, remote="remote" in text, lat=j.get("latitude"), lon=j.get("longitude"),
                        salary_estimate=estimate))
    return out


def _adzuna_place(location: dict) -> str:
    """Adzuna names places like "Ashburn, Loudoun County"; its area list adds the state: "Ashburn, VA"."""
    area = location.get("area") or []
    shown = location.get("display_name") or ""
    state = geo.state_code(area[1]) if len(area) > 1 else ""
    if not state:
        return shown
    town = area[-1] if len(area) >= 4 else shown.split(",")[0].strip()
    return f"{town}, {state}" if town and town != area[1] else area[1]


def usajobs_ready() -> bool:
    return bool(os.environ.get("USAJOBS_API_KEY") and os.environ.get("USAJOBS_EMAIL"))


def usajobs(q: str, place: str = "", radius: int = 25, remote_only: bool = False, **_):
    if not usajobs_ready():
        raise SourceError("needs_key")
    params = {"ResultsPerPage": 100, "Keyword": q}
    if remote_only:
        params["RemoteIndicator"] = "True"
    elif place:
        params["LocationName"] = place
        params["Radius"] = radius
    headers = {"Host": "data.usajobs.gov", "User-Agent": os.environ["USAJOBS_EMAIL"], "Authorization-Key": os.environ["USAJOBS_API_KEY"]}
    key = "usajobs|" + "|".join(f"{k}={v}" for k, v in params.items())
    data = _cached(key, CACHE_SECONDS, lambda: _get("https://data.usajobs.gov/api/search?" + urllib.parse.urlencode(params), headers))
    out = []
    for item in ((data.get("SearchResult") or {}).get("SearchResultItems") or []):
        d = item.get("MatchedObjectDescriptor") or {}
        pay_info = (d.get("PositionRemuneration") or [{}])[0]
        per = "hour" if pay_info.get("RateIntervalCode") == "PH" else "year"
        places = d.get("PositionLocation") or [{}]
        where = d.get("PositionLocationDisplay") or ""
        summary = ((d.get("UserArea") or {}).get("Details") or {}).get("JobSummary") or d.get("QualificationSummary")
        out.append(_job("usajobs", "USAJOBS", d.get("PositionTitle"), d.get("OrganizationName"), where, d.get("PositionURI"),
                        d.get("PublicationStartDate"), summary, _money(pay_info.get("MinimumRange"), pay_info.get("MaximumRange"), per),
                        remote="remote" in where.lower(), lat=places[0].get("Latitude"), lon=places[0].get("Longitude")))
    return out


SOURCES = {
    "adzuna": ("Adzuna", adzuna, "local"),
    "usajobs": ("USAJOBS", usajobs, "local"),
    "remotive": ("Remotive", remotive, "remote"),
    "remoteok": ("Remote OK", remoteok, "remote"),
    "jobicy": ("Jobicy", jobicy, "remote"),
}


# ---------- searching ----------

def _terms(q: str) -> list[str]:
    return [w for w in re.findall(r"[a-z0-9+#.]+", q.lower()) if w not in STOPWORDS and len(w) > 1]


def _score(job: dict, terms: list[str], phrase: str) -> float:
    if not terms:
        return 1.0
    title = job["title"].lower()
    body = f"{job['company']} {job['snippet']}".lower()
    in_title = sum(1 for t in terms if re.search(rf"\b{re.escape(t)}", title))
    in_body = sum(1 for t in terms if re.search(rf"\b{re.escape(t)}", body))
    score = in_title * 3 + in_body
    if in_title == len(terms):
        score += 5
    if phrase and phrase in title:
        score += 4
    return float(score)


def search(q: str, place: str = "", radius: int = 25, mode: str = "both") -> dict:
    """mode: "near" (jobs near the place), "remote" (remote only) or "both"."""
    q = q.strip()
    remote_only = mode == "remote"
    center = geo.locate(place) if place and not remote_only else None
    wanted = [k for k, (_, _, kind) in SOURCES.items() if kind == "local" or mode != "near"]

    jobs, status = [], []
    with ThreadPoolExecutor(max_workers=len(wanted)) as pool:
        futures = {pool.submit(SOURCES[k][1], q, place=place, radius=radius, remote_only=remote_only): k for k in wanted}
        for future in as_completed(futures):
            key = futures[future]
            try:
                found = future.result()
                status.append({"id": key, "name": SOURCES[key][0], "ok": True, "count": len(found)})
                jobs.extend(found)
            except SourceError as e:
                status.append({"id": key, "name": SOURCES[key][0], "ok": False, "needs_key": str(e) == "needs_key", "count": 0})
            except Exception:  # one broken source never stops the others
                status.append({"id": key, "name": SOURCES[key][0], "ok": False, "needs_key": False, "count": 0})

    terms, phrase = _terms(q), q.lower()
    seen, results = set(), []
    for job in jobs:
        if remote_only and not job["remote"]:
            continue
        if job["lat"] is not None and job["lon"] is not None:
            try:
                job["lat"], job["lon"] = float(job["lat"]), float(job["lon"])
            except (TypeError, ValueError):
                job["lat"] = job["lon"] = None
        if job["lat"] is None and not job["remote"]:
            spot = geo.locate(job["location"])
            if spot:
                job["lat"], job["lon"] = spot
        job["distance"] = round(geo.miles(center, (job["lat"], job["lon"])), 1) if center and job["lat"] is not None else None
        if job["distance"] is not None and job["distance"] > radius * 1.1 and not job["remote"]:
            continue
        job["score"] = _score(job, terms, phrase)
        # Remote boards return loose matches; keep only jobs that mention what was searched.
        if terms and job["score"] == 0:
            continue
        dupe = (job["title"].lower(), job["company"].lower())
        if dupe in seen:
            continue
        seen.add(dupe)
        results.append(job)

    results.sort(key=lambda j: (-j["score"], j["posted"] and -datetime.fromisoformat(j["posted"]).timestamp() or 0))
    status.sort(key=lambda s: list(SOURCES).index(s["id"]))
    return {"jobs": results[:300], "total": len(results), "sources": status,
            "center": {"lat": center[0], "lon": center[1]} if center else None}
