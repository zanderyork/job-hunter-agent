from __future__ import annotations

import json
from pathlib import Path

from .config import ModelChoices
from .llm import LLM
from .models import Job, Profile, TailoredAssets


BULLETS_SYSTEM = """You rewrite resume bullets to align with a target job.

Given the candidate's experience and the job description, rewrite 4-6
bullet points that highlight the most relevant impact. Use the
candidate's actual experience — do not fabricate. Output JSON:
{"bullets": ["...", ...]}"""


COVER_SYSTEM = """You write a short cover-letter blurb (3-4 sentences max,
no greeting, no signoff) that connects the candidate's background to one
specific need in the job description. Plain prose. No bullet points.
No buzzwords. Output JSON: {"cover_letter": "..."}"""


def tailor(
    job: Job,
    profile: Profile,
    llm: LLM,
    models: ModelChoices,
    artifacts_dir: str,
) -> TailoredAssets:
    bullets = _bullets(job, profile, llm, models.tailor)
    cover = _cover(job, profile, llm, models.tailor)

    out_dir = Path(artifacts_dir) / "tailored" / job.id.replace(":", "_")
    out_dir.mkdir(parents=True, exist_ok=True)
    resume_path = out_dir / "resume.txt"
    resume_path.write_text(_render_resume(profile, bullets))
    (out_dir / "cover.txt").write_text(cover)

    return TailoredAssets(
        job_id=job.id,
        resume_path=str(resume_path),
        cover_letter=cover,
        bullets=bullets,
    )


def _bullets(job: Job, profile: Profile, llm: LLM, model: str) -> list[str]:
    user = json.dumps(
        {
            "experience": profile.experience,
            "skills": profile.skills,
            "summary": profile.summary,
            "job_title": job.title,
            "job_description": job.description[:3000],
        }
    )
    data = llm.json_call(model, BULLETS_SYSTEM, user, max_tokens=800)
    return list(data.get("bullets", []))


def _cover(job: Job, profile: Profile, llm: LLM, model: str) -> str:
    user = json.dumps(
        {
            "candidate_summary": profile.summary,
            "company": job.company,
            "job_title": job.title,
            "job_description": job.description[:2000],
        }
    )
    data = llm.json_call(model, COVER_SYSTEM, user, max_tokens=400)
    return str(data.get("cover_letter", "")).strip()


def _render_resume(profile: Profile, bullets: list[str]) -> str:
    lines = [profile.full_name, profile.email]
    if profile.phone:
        lines.append(profile.phone)
    lines.extend(["", "SUMMARY", profile.summary, "", "HIGHLIGHTS"])
    lines.extend(f"- {b}" for b in bullets)
    if profile.experience:
        lines.extend(["", "EXPERIENCE"])
        for role in profile.experience:
            lines.append(f"{role.get('title')} — {role.get('company')} ({role.get('dates','')})")
            for b in role.get("bullets", []):
                lines.append(f"  - {b}")
    if profile.skills:
        lines.extend(["", "SKILLS", ", ".join(profile.skills)])
    return "\n".join(lines)
