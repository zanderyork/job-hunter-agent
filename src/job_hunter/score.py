from __future__ import annotations

from .config import ModelChoices
from .llm import LLM
from .models import Job, Profile, Score


SYSTEM = """You score how well a job fits a candidate.

Return a single JSON object with:
- fit: float in [0, 1]
- reasoning: one sentence
- must_haves_met: list of strings the candidate clearly satisfies
- gaps: list of strings the candidate likely lacks

Be calibrated. 0.5 means borderline. Reserve 0.85+ for strong matches.
Output JSON only."""


def score(job: Job, profile: Profile, llm: LLM, models: ModelChoices) -> Score:
    user = f"""<candidate>
{profile.summary}

Skills: {', '.join(profile.skills)}
</candidate>

<job>
Title: {job.title}
Company: {job.company}
Location: {job.location} (remote={job.remote})
Description:
{_truncate(job.description, 3000)}
</job>"""
    data = llm.json_call(models.scorer, SYSTEM, user, max_tokens=400)
    return Score(
        job_id=job.id,
        fit=float(data.get("fit", 0.0)),
        reasoning=str(data.get("reasoning", "")),
        must_haves_met=list(data.get("must_haves_met", [])),
        gaps=list(data.get("gaps", [])),
    )


def _truncate(s: str, n: int) -> str:
    return s if len(s) <= n else s[:n] + "..."
