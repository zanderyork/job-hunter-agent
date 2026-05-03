from __future__ import annotations

from datetime import datetime, timezone

import httpx

from ..models import Job


API = "https://api.lever.co/v0/postings/{company}?mode=json"


def fetch(company: str) -> list[Job]:
    r = httpx.get(API.format(company=company), timeout=30)
    r.raise_for_status()
    out: list[Job] = []
    for j in r.json():
        cats = j.get("categories", {}) or {}
        out.append(
            Job(
                id=f"lever:{company}:{j['id']}",
                source="lever",
                company=company,
                title=j.get("text", ""),
                location=cats.get("location"),
                seniority=cats.get("commitment"),
                description=j.get("descriptionPlain") or j.get("description", ""),
                apply_url=j.get("hostedUrl") or j.get("applyUrl"),
                posted_at=_ms_to_dt(j.get("createdAt")),
                raw=j,
            )
        )
    return out


def _ms_to_dt(ms: int | None) -> datetime | None:
    if not ms:
        return None
    return datetime.fromtimestamp(ms / 1000, tz=timezone.utc)
