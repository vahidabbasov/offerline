"""Checks the keys in .env: Claude (both plans) and the local job search sources. Run: check_ai.bat"""
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent / ".env")

from app import ai, jobsearch  # noqa: E402  (needs .env loaded first)


def check_claude() -> bool:
    print("Claude (cover letters and fit checks)")
    if not ai.is_configured():
        print("  No key yet. Open .env and paste your key after ANTHROPIC_API_KEY=")
        return False
    ok = True
    for plan, model in ai.PLAN_MODELS.items():
        try:
            text, _ = ai._call(model, "Reply with one short word.", "Say hello.", effort="low", max_tokens=200)
            print(f"  OK    {plan:<4} plan ({model}) replied: {text!r}")
        except ai.AIError as e:
            ok = False
            print(f"  FAIL  {plan:<4} plan ({model}): {e}")
    return ok


def check_source(name: str, ready: bool, run, missing: str) -> bool:
    print(f"\n{name} (jobs near a city)")
    if not ready:
        print(f"  Not set up yet. {missing}")
        return False
    try:
        jobs = run("registered nurse", place="Fairfax, VA", radius=25)
    except jobsearch.SourceError as e:
        reason = str(e)
        hint = {"HTTP 401": "The key was rejected. Copy it again.", "HTTP 403": "The key was rejected. Copy it again.",
                "HTTP 429": "Too many requests right now. Try again in a minute."}.get(reason, "Check the values in .env.")
        print(f"  FAIL  {reason}. {hint}")
        return False
    print(f"  OK    found {len(jobs)} registered nurse jobs near Fairfax, VA")
    if jobs:
        print(f"        e.g. {jobs[0]['title']} at {jobs[0]['company'] or 'unnamed company'}, {jobs[0]['location']}")
    return True


def main() -> None:
    results = [
        check_claude(),
        check_source("Adzuna", jobsearch.adzuna_ready(), jobsearch.adzuna, "Add ADZUNA_APP_ID and ADZUNA_APP_KEY to .env."),
        check_source("USAJOBS", jobsearch.usajobs_ready(), jobsearch.usajobs, "Add USAJOBS_API_KEY and USAJOBS_EMAIL to .env."),
    ]
    print("\nAll set. Restart Offerline (close its window, then run run.bat on Windows or sh run.command on a Mac) to use the new keys." if all(results)
          else "\nFix anything marked above, save .env, and run this check again.")


if __name__ == "__main__":
    main()
