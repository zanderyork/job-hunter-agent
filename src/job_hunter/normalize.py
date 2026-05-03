from __future__ import annotations

import re

from selectolax.parser import HTMLParser

from .config import ModelChoices
from .llm import LLM
from .models import Job


SALARY_RE = re.compile(r"\$\s?(\d{2,3})(?:[,\.](\d{3}))?\s?(?:k|K)?\s?[-–to]+\s?\$?\s?(\d{2,3})(?:[,\.](\d{3}))?\s?(?:k|K)?")
SENIORITY_PATTERNS = [
    (re.compile(r"\b(staff|principal)\b", re.I), "staff"),
    (re.compile(r"\b(senior|sr\.?)\b", re.I), "senior"),
    (re.compile(r"\b(junior|jr\.?|entry)\b", re.I), "junior"),
    (re.compile(r"\b(lead)\b", re.I), "lead"),
    (re.compile(r"\b(intern)\b", re.I), "intern"),
]


def normalize(job: Job, llm: LLM | None = None, models: ModelChoices | None = None) -> Job:
    """Fill in missing structured fields from the description.

    Cheap path first (regex on plaintext). LLM only as a fallback when
    salary/seniority remain unknown AND the job description is non-trivial.
    """
    text = _to_text(job.description)

    if job.salary_min is None or job.salary_max is None:
        lo, hi = _extract_salary(text)
        job.salary_min = job.salary_min or lo
        job.salary_max = job.salary_max or hi

    if not job.seniority:
        job.seniority = _extract_seniority(job.title) or _extract_seniority(text)

    if job.remote is None:
        job.remote = _detect_remote(text, job.location)

    needs_ai = (job.salary_min is None and job.salary_max is None and len(text) > 400)
    if needs_ai and llm and models:
        guess = _ai_extract(llm, models.parser, text[:4000])
        job.salary_min = job.salary_min or guess.get("salary_min")
        job.salary_max = job.salary_max or guess.get("salary_max")
        job.seniority = job.seniority or guess.get("seniority")

    return job


def _to_text(html_or_text: str) -> str:
    if "<" in html_or_text and ">" in html_or_text:
        return HTMLParser(html_or_text).text(separator=" ")
    return html_or_text


def _extract_salary(text: str) -> tuple[int | None, int | None]:
    m = SALARY_RE.search(text)
    if not m:
        return None, None

    def to_int(major: str, minor: str | None) -> int:
        n = int(major + (minor or "000"))
        return n * 1000 if n < 1000 else n

    return to_int(m.group(1), m.group(2)), to_int(m.group(3), m.group(4))


def _extract_seniority(text: str) -> str | None:
    for pat, label in SENIORITY_PATTERNS:
        if pat.search(text):
            return label
    return None


def _detect_remote(text: str, location: str | None) -> bool | None:
    blob = f"{location or ''} {text[:1000]}".lower()
    if "remote" in blob:
        return True
    if "on-site" in blob or "onsite" in blob or "in office" in blob:
        return False
    return None


def _ai_extract(llm: LLM, model: str, text: str) -> dict:
    system = (
        "Extract structured fields from a job description. Respond with a "
        "single JSON object with keys: salary_min (int|null), salary_max "
        "(int|null), seniority (one of: intern, junior, mid, senior, staff, "
        "lead, null). Salary in USD per year. Output JSON only."
    )
    return llm.json_call(model, system, text, max_tokens=200)
