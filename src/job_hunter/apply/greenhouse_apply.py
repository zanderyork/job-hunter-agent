from __future__ import annotations

from ..models import ApplicationRecord, ApplicationStatus, Job, Profile, TailoredAssets


def submit(
    job: Job, profile: Profile, assets: TailoredAssets, artifacts_dir: str, headless: bool
) -> ApplicationRecord:
    """Greenhouse forms are mostly standardized. Implement deterministic
    selectors for the common fields (first_name, last_name, email, phone,
    resume upload) here, then delegate optional questions to the generic
    field resolver. Stubbed for now."""
    return ApplicationRecord(
        job_id=job.id,
        status=ApplicationStatus.SKIPPED,
        notes="greenhouse_apply not yet implemented; use generic flow",
    )
