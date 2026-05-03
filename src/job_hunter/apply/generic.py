from __future__ import annotations

from datetime import datetime
from pathlib import Path

import structlog
from playwright.sync_api import Page, sync_playwright

from ..config import ModelChoices
from ..db import DB
from ..llm import LLM
from ..models import ApplicationRecord, ApplicationStatus, Job, Profile, TailoredAssets
from . import fields

log = structlog.get_logger()


def submit(
    job: Job,
    profile: Profile,
    assets: TailoredAssets,
    artifacts_dir: str,
    headless: bool = True,
    db: DB | None = None,
    llm: LLM | None = None,
    models: ModelChoices | None = None,
) -> ApplicationRecord:
    """Generic Playwright applier. Walks visible inputs/textareas, looks up
    each label in the profile, types the value. Conservative: never clicks
    submit unless every required field resolved."""
    shots: dict[str, str] = {}
    artifact_dir = Path(artifacts_dir) / "runs" / job.id.replace(":", "_")
    artifact_dir.mkdir(parents=True, exist_ok=True)

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=headless)
        ctx = browser.new_context()
        page = ctx.new_page()
        try:
            page.goto(str(job.apply_url), wait_until="domcontentloaded")
            shots["loaded"] = _shot(page, artifact_dir / "01_loaded.png")

            unresolved = _fill_form(page, profile, assets, db, llm, models)
            shots["filled"] = _shot(page, artifact_dir / "02_filled.png")

            if unresolved:
                return ApplicationRecord(
                    job_id=job.id,
                    status=ApplicationStatus.FAILED,
                    notes=f"unresolved fields: {unresolved}",
                    artifacts=shots,
                )

            # Submit deliberately omitted from generic flow until per-ATS
            # confirmation is implemented. Mark TAILORED so a human review
            # can complete it, or implement a per-ATS submit button.
            return ApplicationRecord(
                job_id=job.id,
                status=ApplicationStatus.TAILORED,
                submitted_at=datetime.utcnow(),
                notes="generic flow filled form; submit step skipped",
                artifacts=shots,
            )
        finally:
            ctx.close()
            browser.close()


def _shot(page: Page, path: Path) -> str:
    page.screenshot(path=str(path), full_page=True)
    return str(path)


def _fill_form(
    page: Page,
    profile: Profile,
    assets: TailoredAssets,
    db: DB | None,
    llm: LLM | None,
    models: ModelChoices | None,
) -> list[str]:
    unresolved: list[str] = []
    for handle in page.locator("input:visible, textarea:visible").all():
        label = _label_for(page, handle)
        if not label:
            continue
        if db is None:
            field = fields.KNOWN_FIELDS.get(label.strip().lower())
        else:
            field = fields.resolve_field(label, profile, db, llm, models)
        if not field:
            unresolved.append(label)
            continue
        value = fields.value_for(field, profile)
        if not value:
            unresolved.append(label)
            continue
        try:
            handle.fill(value)
        except Exception as e:
            log.warning("fill_failed", label=label, error=str(e))
    return unresolved


def _label_for(page: Page, handle) -> str | None:
    try:
        el_id = handle.get_attribute("id")
        if el_id:
            lbl = page.locator(f"label[for='{el_id}']").first
            if lbl.count():
                return lbl.inner_text()
        return handle.get_attribute("aria-label") or handle.get_attribute("placeholder") or handle.get_attribute("name")
    except Exception:
        return None
