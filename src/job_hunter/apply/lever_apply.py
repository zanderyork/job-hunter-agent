from __future__ import annotations

from ..models import ApplicationRecord, ApplicationStatus, Job, Profile, TailoredAssets


def submit(
    job: Job, profile: Profile, assets: TailoredAssets, artifacts_dir: str, headless: bool
) -> ApplicationRecord:
    """Lever forms share a common shell. Same approach as greenhouse_apply."""
    return ApplicationRecord(
        job_id=job.id,
        status=ApplicationStatus.SKIPPED,
        notes="lever_apply not yet implemented; use generic flow",
    )
