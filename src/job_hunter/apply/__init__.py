from __future__ import annotations

from ..models import ApplicationRecord, Job, Profile, TailoredAssets
from . import generic, greenhouse_apply, lever_apply


def apply(
    job: Job,
    profile: Profile,
    assets: TailoredAssets,
    artifacts_dir: str,
    headless: bool = True,
) -> ApplicationRecord:
    """Dispatch to a per-ATS applier; fall back to generic Playwright flow."""
    if job.source == "greenhouse":
        return greenhouse_apply.submit(job, profile, assets, artifacts_dir, headless)
    if job.source == "lever":
        return lever_apply.submit(job, profile, assets, artifacts_dir, headless)
    return generic.submit(job, profile, assets, artifacts_dir, headless)
