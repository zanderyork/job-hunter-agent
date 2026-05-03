from __future__ import annotations

from .config import FilterRules
from .models import Job


def passes(job: Job, rules: FilterRules) -> tuple[bool, str]:
    """Cheap deterministic prefilter. Run BEFORE any LLM call."""
    blob = f"{job.title}\n{job.description}".lower()

    for kw in rules.exclude_keywords:
        if kw.lower() in blob:
            return False, f"excluded keyword: {kw}"

    for kw in rules.require_keywords:
        if kw.lower() not in blob:
            return False, f"missing required keyword: {kw}"

    if rules.min_salary and job.salary_max and job.salary_max < rules.min_salary:
        return False, f"salary below {rules.min_salary}"

    if rules.seniority_allowlist and job.seniority and job.seniority not in rules.seniority_allowlist:
        return False, f"seniority {job.seniority} not allowed"

    if not _location_ok(job, rules):
        return False, "location not allowed"

    return True, "ok"


def _location_ok(job: Job, rules: FilterRules) -> bool:
    if job.remote and rules.remote_ok:
        return True
    if not rules.locations:
        return True
    if not job.location:
        return rules.remote_ok
    loc = job.location.lower()
    return any(allowed.lower() in loc for allowed in rules.locations)
