from __future__ import annotations

from typing import Iterable

from ..config import SourceConfig
from ..models import Job
from . import ashby, greenhouse, lever


def fetch_all(sources: Iterable[SourceConfig]) -> list[Job]:
    jobs: list[Job] = []
    for src in sources:
        if not src.enabled:
            continue
        if src.type == "greenhouse":
            jobs.extend(greenhouse.fetch(**src.params))
        elif src.type == "lever":
            jobs.extend(lever.fetch(**src.params))
        elif src.type == "ashby":
            jobs.extend(ashby.fetch(**src.params))
        else:
            raise ValueError(f"unknown source type: {src.type}")
    return jobs
