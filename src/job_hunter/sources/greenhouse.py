from __future__ import annotations

from datetime import datetime

import httpx

from ..models import Job


API = "https://boards-api.greenhouse.io/v1/boards/{board}/jobs?content=true"


def fetch(board: str) -> list[Job]:
    """Greenhouse exposes a public JSON board API. No auth, no scraping."""
    r = httpx.get(API.format(board=board), timeout=30)
    r.raise_for_status()
    payload = r.json()
    out: list[Job] = []
    for j in payload.get("jobs", []):
        out.append(
            Job(
                id=f"greenhouse:{board}:{j['id']}",
                source="greenhouse",
                company=board,
                title=j["title"],
                location=(j.get("location") or {}).get("name"),
                description=j.get("content", ""),
                apply_url=j["absolute_url"],
                posted_at=_parse_dt(j.get("updated_at")),
                raw=j,
            )
        )
    return out


def _parse_dt(s: str | None) -> datetime | None:
    if not s:
        return None
    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00"))
    except ValueError:
        return None
