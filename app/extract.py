"""Finds the company, pay, work type and location in job posting text without AI.

The AI reads postings better, but this works for free, instantly, and when AI is off.
"""

import re

STATES = (
    "AL|AK|AZ|AR|CA|CO|CT|DE|FL|GA|HI|ID|IL|IN|IA|KS|KY|LA|ME|MD|MA|MI|MN|MS|MO|MT|NE|NV|NH|NJ|NM|NY|"
    "NC|ND|OH|OK|OR|PA|RI|SC|SD|TN|TX|UT|VT|VA|WA|WV|WI|WY|DC"
)
CITY_STATE = re.compile(rf"\b([A-Z][a-zA-Z.'\-]+(?: [A-Z][a-zA-Z.'\-]+){{0,3}}),\s*({STATES})\b")
LABELED = {
    "company": re.compile(r"^\s*(?:company|employer|organization|organisation|hiring company)\s*[:\-–]\s*(.{2,80})$", re.I | re.M),
    "location": re.compile(r"^\s*(?:location|job location|work location|city)\s*[:\-–]\s*(.{2,80})$", re.I | re.M),
    "salary": re.compile(r"^\s*(?:pay|salary|compensation|wage|pay range|salary range)\s*[:\-–]\s*(.{2,80})$", re.I | re.M),
}
MONEY = r"\$\s?\d[\d,]*(?:\.\d{1,2})?\s?[kK]?"
PAY = re.compile(
    rf"{MONEY}(?:\s*(?:-|–|—|to)\s*{MONEY})?"
    r"(?:\s*(?:/|per|an|a)\s*(?:hour|hr|year|yr|annum|annually|month|week|shift))?",
    re.I,
)
REMOTE = re.compile(r"\b(?:fully remote|100% remote|remote)\b", re.I)
HYBRID = re.compile(r"\bhybrid\b", re.I)
ONSITE = re.compile(r"\b(?:on[- ]?site|in[- ]office|in[- ]person)\b", re.I)
ABOUT = re.compile(r"^\s*(?:about|join|why work at|working at)\s+((?:the\s+)?[A-Z][\w&.,'’\- ]{1,50}?)\s*[:!?]?\s*$", re.M)
SPLIT = re.compile(r"\s+(?:-|–|—|\||·|•|@|at)\s+")
JOB_BOARDS = {"linkedin", "indeed", "glassdoor", "ziprecruiter", "monster", "greenhouse", "lever", "workday", "careers", "jobs", "job board", "remote"}


def guess_fields(text: str, title_hint: str = "") -> dict:
    """Returns whatever it can find; empty strings for the rest."""
    head = "\n".join(text.splitlines()[:12])
    fields = {"title": "", "company": "", "location": "", "work_type": "", "salary": ""}

    for key, pattern in LABELED.items():
        match = pattern.search(text)
        if match:
            fields[key] = _tidy(match.group(1))

    if not fields["salary"]:
        fields["salary"] = _pay(text)
    else:
        fields["salary"] = _pay(fields["salary"]) or fields["salary"]

    if HYBRID.search(text):
        fields["work_type"] = "Hybrid"
    elif REMOTE.search(head) or (REMOTE.search(text) and not ONSITE.search(text)):
        fields["work_type"] = "Remote"
    elif ONSITE.search(text):
        fields["work_type"] = "On-site"

    if not fields["location"]:
        match = CITY_STATE.search(head) or CITY_STATE.search(text)
        if match:
            fields["location"] = f"{match.group(1)}, {match.group(2)}"

    title, company = _title_and_company(title_hint or _first_line(text), head, fields["location"])
    fields["title"] = title
    if not fields["company"]:
        fields["company"] = company or _about_company(text)
    return fields


def _title_and_company(title_line: str, head: str, location: str) -> tuple[str, str]:
    """Handles "Nurse at Acme", "Nurse - Acme - Fairfax, VA", and a company on the line below the title."""
    parts = [p.strip() for p in SPLIT.split(title_line) if p.strip()]
    title = parts[0] if parts else title_line.strip()
    company = ""
    for part in parts[1:]:
        if _looks_like_company(part, location):
            company = part
            break
    if not company:
        lines = [line.strip() for line in head.splitlines() if line.strip()]
        if len(lines) > 1 and lines[0].strip() == title_line.strip():
            candidate = SPLIT.split(lines[1])[0].strip()
            candidate = re.sub(r",\s*$", "", candidate)
            if _looks_like_company(candidate, location) and len(candidate.split()) <= 6:
                company = candidate
    return _tidy(title)[:120], _tidy(company)


def _looks_like_company(text: str, location: str) -> bool:
    lowered = text.lower().strip()
    if not lowered or lowered in JOB_BOARDS or any(board in lowered for board in ("linkedin", "indeed", "glassdoor")):
        return False
    if CITY_STATE.fullmatch(text.strip()) or (location and text.strip() == location):
        return False
    if PAY.search(text) or REMOTE.fullmatch(text.strip()) or HYBRID.search(text) or ONSITE.fullmatch(text.strip()):
        return False
    if re.search(r"\b(full[- ]time|part[- ]time|contract|temporary|shift)\b", text, re.I):
        return False
    return bool(re.match(r"[A-Z0-9]", text.strip()))


def _about_company(text: str) -> str:
    match = ABOUT.search(text)
    if not match:
        return ""
    name = match.group(1).strip()
    if name.lower().startswith(("the role", "the job", "the position", "the team", "us", "our team", "this role", "you")):
        return ""
    return _tidy(name)


def _pay(text: str) -> str:
    for match in PAY.finditer(text):
        value = match.group(0).strip()
        if re.search(r"\d{2,}", value.replace(",", "")):
            return re.sub(r"\s*(?:-|–|—)\s*", " – ", value)
    return ""


def _first_line(text: str) -> str:
    return next((line.strip() for line in text.splitlines() if line.strip()), "")


def _tidy(value: str) -> str:
    return re.sub(r"\s+", " ", value).strip(" .,;:-–|")[:200]
