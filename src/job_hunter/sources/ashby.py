from __future__ import annotations

import httpx

from ..models import Job


API = "https://api.ashbyhq.com/posting-api/job-board/{org}?includeCompensation=true"


def fetch(org: str) -> list[Job]:
    r = httpx.get(API.format(org=org), timeout=30)
    r.raise_for_status()
    payload = r.json()
    out: list[Job] = []
    for j in payload.get("jobs", []):
        comp = (j.get("compensation") or {})
        out.append(
            Job(
                id=f"ashby:{org}:{j['id']}",
                source="ashby",
                company=org,
                title=j.get("title", ""),
                location=j.get("locationName"),
                remote=j.get("isRemote"),
                salary_min=_int(comp.get("compensationTierSummary", {}).get("min")),
                salary_max=_int(comp.get("compensationTierSummary", {}).get("max")),
                description=j.get("descriptionHtml", ""),
                apply_url=j.get("jobUrl") or j.get("applyUrl"),
                raw=j,
            )
        )
    return out


def _int(v) -> int | None:
    try:
        return int(v) if v is not None else None
    except (TypeError, ValueError):
        return None
