"""Claude API calls: fit checks, cover letters, quick edits and reading job fields."""

import json
import os
import re

import anthropic

# Free users get the fast, cheap model; Pro gets the stronger writer.
PLAN_MODELS = {"free": "claude-haiku-5-5", "pro": "claude-sonnet-5-5"}
QUICK_MODEL = "claude-haiku-5-5"

# USD per million tokens: input, output, cache read. Cache writes cost 1.25x input.
PRICES = {
    "claude-haiku-5-5": (0.10, 0.50, 0.01),
    "claude-sonnet-5-5": (2.00, 10.00, 0.20),
    "claude-opus-5-5": (4.00, 20.00, 0.20),
}

_client: anthropic.Anthropic | None = None


class AIError(Exception):
    def __init__(self, message: str, status: int = 502):
        super().__init__(message)
        self.message = message
        self.status = status


OFF_MESSAGE = "AI features are switched off right now. Please try again later."


def _owner_log(message: str) -> None:
    # Problems with the owner's key go to the server window, not to users.
    print(f"[Offerline AI] {message}", flush=True)


def is_configured() -> bool:
    return bool(os.environ.get("ANTHROPIC_API_KEY"))


def reset_client() -> None:
    global _client
    _client = None


def _get_client() -> anthropic.Anthropic:
    global _client
    if not is_configured():
        # The key belongs to the site owner and lives in .env; users never see or enter it.
        _owner_log("ANTHROPIC_API_KEY is missing from .env, so AI features are off.")
        raise AIError(OFF_MESSAGE, 503)
    if _client is None:
        _client = anthropic.Anthropic(timeout=120.0)
    return _client


def _call(model: str, system: str, prompt: str, *, schema: dict | None = None, effort: str = "medium", max_tokens: int = 8000) -> tuple[str, dict]:
    client = _get_client()
    output_config: dict = {"effort": effort}
    if schema:
        output_config["format"] = {"type": "json_schema", "schema": schema}
    kwargs = dict(
        model=model,
        max_tokens=max_tokens,
        # The rules and the CV are the same on every call, so they go first and get cached.
        system=[{"type": "text", "text": system, "cache_control": {"type": "ephemeral"}}],
        messages=[{"role": "user", "content": prompt}],
        output_config=output_config,
    )
    try:
        if model == PLAN_MODELS["pro"]:
            response = client.beta.messages.create(
                betas=["server-side-fallback-2026-07-01"], fallbacks="default", **kwargs
            )
        else:
            response = client.messages.create(**kwargs)
    except anthropic.AuthenticationError as e:
        _owner_log("ANTHROPIC_API_KEY in .env was rejected. Copy it again from console.anthropic.com.")
        raise AIError(OFF_MESSAGE, 503) from e
    except anthropic.PermissionDeniedError as e:
        _owner_log(f"The API key has no access to {model}. Check the key's workspace at console.anthropic.com.")
        raise AIError(OFF_MESSAGE, 503) from e
    except anthropic.RateLimitError as e:
        raise AIError("The AI service is busy right now. Try again in a minute.", 503) from e
    except anthropic.APIConnectionError as e:
        raise AIError("Couldn't reach the AI service. Check your internet connection.", 503) from e
    except anthropic.APIStatusError as e:
        if e.status_code == 400 and "credit" in str(e.message).lower():
            _owner_log("The Anthropic account is out of credit. Add credit at console.anthropic.com > Billing.")
            raise AIError(OFF_MESSAGE, 503) from e
        _owner_log(f"Anthropic API error {e.status_code}: {e.message}")
        raise AIError(f"The AI service returned an error ({e.status_code}). Try again.", 502) from e

    if response.stop_reason == "refusal":
        raise AIError("The AI declined this request. Try editing the job text and run it again.", 422)
    if response.stop_reason == "max_tokens":
        raise AIError("The answer was cut off. Try again.", 502)

    text = "".join(block.text for block in response.content if block.type == "text").strip()
    return text, _usage(response)


def _usage(response) -> dict:
    u = response.usage
    model = response.model if response.model in PRICES else PLAN_MODELS["pro"]
    price_in, price_out, price_cache = PRICES[model]
    cache_read = u.cache_read_input_tokens or 0
    cache_write = u.cache_creation_input_tokens or 0
    cost = (
        u.input_tokens * price_in
        + cache_write * price_in * 1.25
        + cache_read * price_cache
        + u.output_tokens * price_out
    ) / 1_000_000
    return {
        "model": response.model,
        "input_tokens": u.input_tokens + cache_write + cache_read,
        "output_tokens": u.output_tokens,
        "cache_read_tokens": cache_read,
        "cost_usd": round(cost, 6),
    }


def _resume_block(profile: dict) -> str:
    name = profile.get("name") or "the candidate"
    return f"<candidate_name>{name}</candidate_name>\n<resume>\n{profile['resume_text']}\n</resume>"


def _job_block(job: dict) -> str:
    fields = [
        ("Job title", job.get("title")),
        ("Company", job.get("company")),
        ("Location", job.get("location")),
        ("Work type", job.get("work_type")),
        ("Pay", job.get("salary")),
    ]
    header = "\n".join(f"{label}: {value}" for label, value in fields if value)
    return f"<job_posting>\n{header}\n\n{job.get('description') or '(No description saved.)'}\n</job_posting>"


FIT_SYSTEM = """You are Offerline's job-fit checker. You compare one job posting with one candidate's resume and report honestly how well they match.

Offerline is used for every kind of job: hourly and shift work, trades, healthcare, retail, education, office and technical roles. Judge the candidate by what this particular job needs.

Rules:
- Count something as a strength only when the resume actually shows it. Don't assume skills.
- Gaps are requirements from the posting that the resume doesn't show. Mention required items before nice-to-haves.
- "highlight" lists what the candidate should put first in the application for this job, using real items from the resume.
- Score from 0 to 100: 85-100 meets nearly all requirements; 70-84 good match with small gaps; 50-69 partial match; below 50 weak match.
- Write short, plain phrases a non-expert understands. 2 to 5 items per list. No list item over 15 words.
- The summary is one sentence.

"""

FIT_SCHEMA = {
    "type": "object",
    "properties": {
        "score": {"type": "integer"},
        "summary": {"type": "string"},
        "strengths": {"type": "array", "items": {"type": "string"}},
        "gaps": {"type": "array", "items": {"type": "string"}},
        "highlight": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["score", "summary", "strengths", "gaps", "highlight"],
    "additionalProperties": False,
}


def fit_check(profile: dict, job: dict) -> tuple[dict, dict]:
    model = PLAN_MODELS[profile["plan"]]
    text, usage = _call(
        model,
        FIT_SYSTEM + _resume_block(profile),
        _job_block(job) + "\n\nCheck how well the candidate fits this job.",
        schema=FIT_SCHEMA,
    )
    try:
        result = json.loads(text)
    except json.JSONDecodeError as e:
        raise AIError("The fit check came back in an unexpected format. Try again.") from e
    result["score"] = max(0, min(100, int(result["score"])))
    return result, usage


TONES = {
    "professional": "Professional: polite, confident and clear. Suits most employers.",
    "warm": "Warm: friendly and personal, still professional. Suits small businesses, schools, healthcare and nonprofits.",
    "direct": "Direct: short sentences, gets to the point fast, focuses on results.",
}

LETTER_SYSTEM = """You write cover letters for Offerline users. Each letter is for one specific job.

Rules:
- One page: 250 to 350 words in 3 or 4 paragraphs.
- Use only facts found in the resume. Never invent employers, job titles, dates, numbers, degrees, licenses or certifications.
- Paragraph 1: name the role and give one specific reason the candidate fits it.
- Middle: the 2 or 3 strongest matches between the resume and the posting, each backed by something concrete from the resume.
- Mention a missing requirement only when the resume shows the candidate is working toward it.
- Close briefly and ask for a conversation.
- Plain, natural language. Avoid stock phrases such as "I am writing to express my interest", "passionate", "dynamic", "go-getter" or "I believe I would be a great fit".
- Start with "Dear <contact name>," when a contact name is given, otherwise "Dear Hiring Manager,".
- End with "Sincerely," and the candidate's name on the next line.
- Output only the letter: no subject line, no address block, no notes, and no placeholders in square brackets. If the company name is unknown, don't name it.
- Separate paragraphs with one blank line.

"""


def cover_letter(profile: dict, job: dict, tone: str) -> tuple[str, dict]:
    model = PLAN_MODELS[profile["plan"]]
    extra = ""
    if job.get("contact"):
        extra += f"\nContact name: {job['contact']}"
    if job.get("fit"):
        fit = job["fit"]
        extra += "\nStrongest matches found by the fit check: " + "; ".join(fit.get("strengths", []) + fit.get("highlight", []))
    prompt = f"{_job_block(job)}\n\nTone: {TONES[tone]}{extra}\n\nWrite the cover letter."
    text, usage = _call(model, LETTER_SYSTEM + _resume_block(profile), prompt)
    return clean_letter(text), usage


def clean_letter(text: str) -> str:
    """Removes wrapper tags, code fences and bold markers the model sometimes echoes back."""
    text = re.sub(r"</?\s*letter\s*>", "", text, flags=re.I)
    text = re.sub(r"^```[a-z]*\s*|\s*```$", "", text.strip())
    text = re.sub(r"\*\*(.+?)\*\*", r"\1", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


REVISIONS = {
    "shorter": "Make the letter about 30% shorter. Keep the strongest points and the greeting and sign-off.",
    "formal": "Make the tone more formal and polished.",
    "warmer": "Make the tone warmer and friendlier, while staying professional.",
}

REVISE_SYSTEM = """You edit cover letters. Apply the requested change and return only the full revised letter.
Keep every fact the same. Don't add new facts, numbers or claims. Keep the greeting, the sign-off and the blank lines between paragraphs.
Output only the letter text itself, with no tags, headings or notes."""


def revise_letter(body: str, instruction: str) -> tuple[str, dict]:
    prompt = f"<letter>\n{body}\n</letter>\n\nChange: {REVISIONS[instruction]}"
    text, usage = _call(QUICK_MODEL, REVISE_SYSTEM, prompt, effort="low")
    return clean_letter(text), usage


FIELDS_SYSTEM = """You read job postings and pull out basic details. Use only what the text says.
Use an empty string for anything the text doesn't state. work_type is one of: Remote, Hybrid, On-site, or empty.
salary is the pay exactly as written (hourly or yearly), or empty. title is the job title only, without the company name."""

FIELDS_SCHEMA = {
    "type": "object",
    "properties": {
        "title": {"type": "string"},
        "company": {"type": "string"},
        "location": {"type": "string"},
        "work_type": {"type": "string"},
        "salary": {"type": "string"},
    },
    "required": ["title", "company", "location", "work_type", "salary"],
    "additionalProperties": False,
}


def read_job_fields(description: str) -> tuple[dict, dict]:
    text, usage = _call(
        QUICK_MODEL,
        FIELDS_SYSTEM,
        f"<job_posting>\n{description[:12000]}\n</job_posting>",
        schema=FIELDS_SCHEMA,
        effort="low",
    )
    return json.loads(text), usage
