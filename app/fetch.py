"""Reads a job posting from a link, and explains in plain words when it can't."""

import html as html_lib
import json
import re
import socket
import urllib.error
import urllib.request
from urllib.parse import parse_qs, urlparse

from bs4 import BeautifulSoup

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/130.0 Safari/537.36"
)
MAX_BYTES = 3_000_000
MAX_DESCRIPTION = 20_000

# Sites known to block apps from reading their job pages.
KNOWN_SITES = {
    "linkedin.com": "LinkedIn",
    "indeed.com": "Indeed",
    "glassdoor.com": "Glassdoor",
    "ziprecruiter.com": "ZipRecruiter",
    "monster.com": "Monster",
}

JOB_WORDS = re.compile(
    r"responsibilit|requirement|qualification|experience|duties|skills|benefits|apply|salary|per hour|full[- ]time|part[- ]time",
    re.I,
)
SIGN_IN_URL = re.compile(r"login|signin|sign-in|authwall|auth/|/account", re.I)


class LinkError(Exception):
    """A link we couldn't read. `code` is stable for the UI, `message` is shown to the user."""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


# Anti-bot services send apps to a check page (often a CAPTCHA) instead of the job.
# Offerline doesn't try to get past these; it tells the person to paste the text.
BOT_WALL_HOSTS = ("perfdrive.com", "captcha-delivery.com", "geo.captcha-delivery.com", "px-captcha.com")
BOT_WALL_MARKERS = (
    "Radware Captcha", "shieldsquare", "cf-chl", "Just a moment...", "_Incapsula_Resource",
    "captcha-delivery.com", "px-captcha", "Pardon Our Interruption", "Request unsuccessful. Incapsula",
)


def behind_bot_wall(final_url: str, html: str) -> bool:
    host = urlparse(final_url).netloc.lower()
    return any(host == h or host.endswith("." + h) for h in BOT_WALL_HOSTS) or any(m in html[:20_000] for m in BOT_WALL_MARKERS)


def site_name(host: str) -> str:
    host = host.lower().removeprefix("www.")
    for domain, name in KNOWN_SITES.items():
        if host == domain or host.endswith("." + domain):
            return name
    return host


def blocked(site: str) -> LinkError:
    if site in KNOWN_SITES.values():
        reason = f"We couldn't open this {site} job. {site} blocks other apps from reading its job pages."
    else:
        reason = f"We couldn't open this job. The website ({site}) uses a security check that stops apps from reading its pages."
    return LinkError(
        "blocked",
        f"{reason} Open the posting, copy the job description, and paste it below. Everything else works the same.",
    )


def _download(url: str, site: str) -> tuple[str, str]:
    request = urllib.request.Request(
        url,
        headers={"User-Agent": USER_AGENT, "Accept": "text/html,application/xhtml+xml", "Accept-Language": "en-US,en;q=0.9"},
    )
    try:
        with urllib.request.urlopen(request, timeout=15) as response:
            final_url = response.geturl()
            charset = response.headers.get_content_charset() or "utf-8"
            return final_url, response.read(MAX_BYTES).decode(charset, errors="replace")
    except urllib.error.HTTPError as e:
        # Blocking sites often answer apps with 404 or 999 even for live jobs.
        if e.code in (401, 403, 429, 999) or site in KNOWN_SITES.values():
            raise blocked(site) from e
        if e.code in (404, 410):
            raise LinkError(
                "removed",
                "This posting no longer exists. It may have been filled or taken down. "
                "If you still have the text, paste it below.",
            ) from e
        raise LinkError("unknown", "We couldn't read this link. Paste the job text below instead.") from e
    except (urllib.error.URLError, socket.timeout, TimeoutError, ConnectionError) as e:
        raise LinkError(
            "unreachable",
            "We couldn't reach this website. Check the link and your internet connection, or paste the job text below.",
        ) from e


def _is_job(job: dict | None) -> bool:
    return bool(job) and len(job["description"]) >= 200 and bool(JOB_WORDS.search(job["description"]))


def fetch_job(url: str) -> dict:
    url = url.strip()
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise LinkError(
            "not_a_link",
            "That doesn't look like a web link. Check it, or paste the job text below instead.",
        )
    site = site_name(parsed.netloc)

    job = _from_hiring_system(url)
    if not job:
        # iCIMS shows the posting inside a frame; asking for the frame's version returns the text.
        if "icims.com" in parsed.netloc and "in_iframe" not in parsed.query:
            url_to_read = url + ("&" if parsed.query else "?") + "in_iframe=1"
        else:
            url_to_read = url
        final_url, html = _download(url_to_read, site)

        if SIGN_IN_URL.search(urlparse(final_url).path):
            raise LinkError(
                "sign_in",
                "This page asks you to sign in, so we can't see the job. Paste the job description below instead.",
            )
        if behind_bot_wall(final_url, html):
            raise blocked(site)

        job = _from_embedded_greenhouse(url, html)
        if not job:
            soup = BeautifulSoup(html, "html.parser")
            structured = _from_structured_data(soup)
            page = _from_page_text(soup)
            if _is_job(structured):
                job = structured
            elif _is_job(page):
                # Keep any clean fields the page's job data had, with the fuller visible text.
                job = {**page, **{k: v for k, v in (structured or {}).items() if v and k != "description"}}
                job["description"] = page["description"]
                job["needs_fields"] = True

    if not _is_job(job):
        if site in KNOWN_SITES.values():
            raise blocked(site)
        raise LinkError(
            "not_job",
            "We couldn't find a job description on this page. Some sites only show the job after it loads in a browser. "
            "Open the posting, copy the description, and paste it below.",
        )
    job["url"] = url
    job["description"] = job["description"][:MAX_DESCRIPTION]
    return job


def _from_embedded_greenhouse(url: str, html: str) -> dict | None:
    """Company career pages often embed a Greenhouse board and pass the job as ?gh_jid=123."""
    job_id = parse_qs(urlparse(url).query).get("gh_jid", [None])[0]
    board = re.search(r"greenhouse\.io/embed/job_board(?:/js)?\?for=([\w-]+)", html)
    if not (job_id and board):
        return None
    return _greenhouse(urlparse(f"https://boards.greenhouse.io/{board.group(1)}/jobs/{job_id}"))


def _from_structured_data(soup: BeautifulSoup) -> dict | None:
    """Most job boards embed a schema.org JobPosting, which gives clean fields without AI."""
    for script in soup.find_all("script", type="application/ld+json"):
        try:
            data = json.loads(script.string or "")
        except (json.JSONDecodeError, TypeError):
            continue
        for item in _walk(data):
            if item.get("@type") == "JobPosting" or (isinstance(item.get("@type"), list) and "JobPosting" in item["@type"]):
                return {
                    "title": _text(item.get("title")),
                    "company": _text((item.get("hiringOrganization") or {}).get("name")) if isinstance(item.get("hiringOrganization"), dict) else "",
                    "location": _location(item.get("jobLocation")),
                    "work_type": "Remote" if item.get("jobLocationType") == "TELECOMMUTE" else "",
                    "salary": _salary(item.get("baseSalary")),
                    "description": _html_to_text(item.get("description") or ""),
                    "needs_fields": False,
                }
    return None


def _from_page_text(soup: BeautifulSoup) -> dict | None:
    # Forms stay: many career sites wrap the whole page in one.
    for tag in soup(["script", "style", "noscript", "nav", "footer", "svg", "button", "select"]):
        tag.decompose()
    if not soup.body:
        return None
    # Prefer the main content, unless it's an empty shell and the text sits elsewhere on the page.
    candidates = [c for c in (soup.find("main"), soup.find("article"), soup.find(attrs={"role": "main"})) if c]
    body = next((c for c in candidates if len(c.get_text(" ", strip=True)) >= 300), soup.body)
    og_title = soup.find("meta", property="og:title")
    og_site = soup.find("meta", property="og:site_name")
    h1 = soup.find("h1")
    title = (og_title.get("content") if og_title else None) or (h1.get_text(strip=True) if h1 else None) or (soup.title.string if soup.title else "")
    site = _text(og_site.get("content")) if og_site else ""
    return {
        "title": _text(title),
        # A company's own careers site usually names itself here; job boards name themselves, so skip those.
        "company": "" if site.lower() in ("greenhouse", "lever", "workday", "smartrecruiters", "bamboohr", "jobs", "careers") else site,
        "location": "",
        "work_type": "",
        "salary": "",
        "description": _clean(body.get_text("\n")),
        "needs_fields": True,
    }


def _walk(data):
    if isinstance(data, list):
        for item in data:
            yield from _walk(item)
    elif isinstance(data, dict):
        yield data
        if "@graph" in data:
            yield from _walk(data["@graph"])


def _text(value) -> str:
    return re.sub(r"\s+", " ", str(value or "")).strip()[:200]


def _location(value) -> str:
    places = value if isinstance(value, list) else [value]
    names = []
    for place in places:
        if not isinstance(place, dict):
            continue
        address = place.get("address") or {}
        if isinstance(address, dict):
            parts = [address.get("addressLocality"), address.get("addressRegion")]
            name = ", ".join(_text(p) for p in parts if p)
            if name:
                names.append(name)
    return "; ".join(dict.fromkeys(names))[:200]


def _salary(value) -> str:
    if not isinstance(value, dict):
        return ""
    amount = value.get("value") or {}
    currency = value.get("currency", "")
    if not isinstance(amount, dict):
        return _text(amount)
    low, high, unit = amount.get("minValue"), amount.get("maxValue"), (amount.get("unitText") or "").lower()
    symbol = "$" if currency in ("USD", "") else currency + " "
    if low and high:
        text = f"{symbol}{low:,} – {symbol}{high:,}" if isinstance(low, (int, float)) and isinstance(high, (int, float)) else f"{low} – {high}"
    else:
        text = f"{symbol}{amount.get('value') or low or high}"
    return f"{text} per {unit}" if unit else text


def _html_to_text(html: str) -> str:
    return _clean(BeautifulSoup(html, "html.parser").get_text("\n"))


def _clean(text: str) -> str:
    lines = [re.sub(r"[ \t\xa0]+", " ", line).strip() for line in text.splitlines()]
    return re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip()


# ---------- hiring systems that build the page with scripts ----------
# Their pages arrive almost empty, but each one has a public job feed with the same posting.

def _get_json(url: str):
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=15) as response:
            return json.loads(response.read(MAX_BYTES).decode("utf-8", errors="replace"))
    except (urllib.error.URLError, socket.timeout, TimeoutError, ConnectionError, ValueError):
        return None


def _job(title="", company="", location="", work_type="", salary="", description="") -> dict:
    return {"title": _text(title), "company": _text(company), "location": _text(location), "work_type": work_type,
            "salary": _text(salary), "description": _clean(description), "needs_fields": not (location and title)}


def _workday(parsed) -> dict | None:
    # https://acme.wd5.myworkdayjobs.com/en-US/External/job/Austin-TX/Nurse_R123
    host = parsed.netloc
    if not host.endswith("myworkdayjobs.com"):
        return None
    parts = [p for p in parsed.path.split("/") if p]
    if parts and re.fullmatch(r"[a-z]{2}-[A-Z]{2}", parts[0]):
        parts = parts[1:]
    if "job" not in parts:
        return None
    site = parts[0]
    rest = "/".join(parts[parts.index("job"):])
    tenant = host.split(".")[0]
    data = _get_json(f"https://{host}/wday/cxs/{tenant}/{site}/{rest}")
    info = (data or {}).get("jobPostingInfo")
    if not info:
        return None
    remote = (info.get("remoteType") or "").lower()
    work_type = "Remote" if "remote" in remote else "Hybrid" if "hybrid" in remote else ""
    # Workday names often start with an internal code, like "2100 NVIDIA USA".
    company = re.sub(r"^\d+\s+", "", ((data.get("hiringOrganization") or {}).get("name")) or tenant)
    return _job(info.get("title"), company, info.get("location"), work_type, "", _html_to_text(info.get("jobDescription") or ""))


def _greenhouse(parsed) -> dict | None:
    # https://boards.greenhouse.io/acme/jobs/123  or  https://job-boards.greenhouse.io/acme/jobs/123
    if "greenhouse.io" not in parsed.netloc:
        return None
    match = re.search(r"/([^/]+)/jobs/(\d+)", parsed.path)
    if not match:
        return None
    board, job_id = match.groups()
    data = _get_json(f"https://boards-api.greenhouse.io/v1/boards/{board}/jobs/{job_id}")
    if not data or not data.get("content"):
        return None
    return _job(data.get("title"), data.get("company_name") or board, (data.get("location") or {}).get("name"), "", "",
                _html_to_text(html_lib.unescape(data["content"])))


def _lever(parsed) -> dict | None:
    # https://jobs.lever.co/acme/1b2c3d...
    if parsed.netloc not in ("jobs.lever.co", "jobs.eu.lever.co"):
        return None
    parts = [p for p in parsed.path.split("/") if p]
    if len(parts) < 2:
        return None
    api = "api.eu.lever.co" if ".eu." in parsed.netloc else "api.lever.co"
    data = _get_json(f"https://{api}/v0/postings/{parts[0]}/{parts[1]}")
    if not data or not data.get("text"):
        return None
    sections = [data.get("descriptionPlain") or ""]
    for block in data.get("lists") or []:
        sections.append(block.get("text", "") + "\n" + _html_to_text(block.get("content", "")))
    sections.append(data.get("additionalPlain") or "")
    categories = data.get("categories") or {}
    place = (data.get("workplaceType") or "").lower()
    work_type = {"remote": "Remote", "hybrid": "Hybrid", "onsite": "On-site"}.get(place, "")
    salary = ""
    if isinstance(data.get("salaryRange"), dict):
        r = data["salaryRange"]
        if r.get("min") and r.get("max"):
            salary = f"${r['min']:,} – ${r['max']:,} per {(r.get('interval') or 'year').replace('per-', '').replace('-', ' ')}"
    return _job(data.get("text"), _slug_name(parts[0]), categories.get("location"), work_type, salary, "\n\n".join(s for s in sections if s))


def _ashby(parsed) -> dict | None:
    # https://jobs.ashbyhq.com/acme/1b2c3d...
    if parsed.netloc != "jobs.ashbyhq.com":
        return None
    parts = [p for p in parsed.path.split("/") if p]
    if len(parts) < 2:
        return None
    data = _get_json(f"https://api.ashbyhq.com/posting-api/job-board/{parts[0]}?includeCompensation=true")
    for job in (data or {}).get("jobs", []):
        if job.get("id") == parts[1]:
            work_type = "Remote" if job.get("isRemote") else ""
            pay = ((job.get("compensation") or {}).get("compensationTierSummary")) or ""
            return _job(job.get("title"), _slug_name(parts[0]), job.get("location"), work_type, pay,
                        job.get("descriptionPlain") or _html_to_text(job.get("descriptionHtml") or ""))
    return None


def _smartrecruiters(parsed) -> dict | None:
    # https://jobs.smartrecruiters.com/Acme/743999999999999-nurse
    if parsed.netloc != "jobs.smartrecruiters.com":
        return None
    parts = [p for p in parsed.path.split("/") if p]
    if len(parts) < 2:
        return None
    job_id = parts[1].split("-")[0]
    data = _get_json(f"https://api.smartrecruiters.com/v1/companies/{parts[0]}/postings/{job_id}")
    if not data or not data.get("name"):
        return None
    sections = ((data.get("jobAd") or {}).get("sections")) or {}
    text = "\n\n".join(
        f"{s.get('title', '')}\n{_html_to_text(s.get('text', ''))}" for s in sections.values() if isinstance(s, dict) and s.get("text")
    )
    loc = data.get("location") or {}
    place = ", ".join(v for v in (loc.get("city"), loc.get("region")) if v)
    work_type = "Remote" if loc.get("remote") else "Hybrid" if loc.get("hybrid") else ""
    return _job(data.get("name"), (data.get("company") or {}).get("name") or parts[0], place, work_type, "", text)


def _slug_name(slug: str) -> str:
    """Turns a link name like "acme-health" into "Acme Health" when it's all lowercase."""
    return slug.replace("-", " ").title() if slug.islower() else slug


ATS_READERS = (_workday, _greenhouse, _lever, _ashby, _smartrecruiters)


def _from_hiring_system(url: str) -> dict | None:
    parsed = urlparse(url)
    for reader in ATS_READERS:
        job = reader(parsed)
        if job and len(job["description"]) >= 200:
            return job
    return None
