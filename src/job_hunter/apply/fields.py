from __future__ import annotations

import hashlib
import re

from ..config import ModelChoices
from ..db import DB
from ..llm import LLM
from ..models import Profile


KNOWN_FIELDS: dict[str, str] = {
    "first name": "first_name",
    "last name": "last_name",
    "full name": "full_name",
    "name": "full_name",
    "email": "email",
    "e-mail": "email",
    "phone": "phone",
    "mobile": "phone",
    "linkedin": "links.linkedin",
    "github": "links.github",
    "portfolio": "links.portfolio",
    "website": "links.website",
    "city": "location",
    "current location": "location",
    "location": "location",
    "work authorization": "work_authorization",
    "authorized to work": "work_authorization",
    "salary": "target_salary_min",
    "expected salary": "target_salary_min",
}


SYSTEM = """Map a job-application form-field label to a candidate-profile
attribute. Choose exactly one of:
- full_name, first_name, last_name, email, phone, location
- links.linkedin, links.github, links.portfolio, links.website
- work_authorization, target_salary_min
- canned:<key> where <key> is one of the candidate's canned answers
- skip (if the field cannot be answered from the profile)

Output JSON: {"field": "..."}"""


def resolve_field(
    label: str,
    profile: Profile,
    db: DB,
    llm: LLM | None = None,
    models: ModelChoices | None = None,
) -> str | None:
    """Return a profile-path string (e.g. 'full_name') for a given label, or
    None if it can't be answered. Cheap dict lookup -> cache -> AI fallback."""
    norm = _normalize_label(label)

    if norm in KNOWN_FIELDS:
        return KNOWN_FIELDS[norm]

    h = hashlib.sha256(norm.encode()).hexdigest()[:16]
    cached = db.cached_field_map(h)
    if cached:
        return None if cached == "skip" else cached

    if not (llm and models):
        return None

    user = (
        f"Label: {label}\n"
        f"Available canned answers: {list(profile.canned_answers.keys())}"
    )
    data = llm.json_call(models.field_mapper, SYSTEM, user, max_tokens=80)
    field = str(data.get("field", "skip")).strip()
    db.cache_field_map(h, field)
    return None if field == "skip" else field


def value_for(field: str, profile: Profile) -> str | None:
    if field.startswith("canned:"):
        return profile.canned_answers.get(field.split(":", 1)[1])
    if field.startswith("links."):
        return profile.links.get(field.split(".", 1)[1])
    if field == "first_name":
        return profile.full_name.split()[0]
    if field == "last_name":
        parts = profile.full_name.split()
        return parts[-1] if len(parts) > 1 else ""
    if field == "target_salary_min":
        return str(profile.target_salary_min) if profile.target_salary_min else None
    val = getattr(profile, field, None)
    return str(val) if val is not None else None


def _normalize_label(s: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[*:?]", "", s.strip().lower()))
