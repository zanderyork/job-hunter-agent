from __future__ import annotations

import argparse
import sys
from datetime import datetime

import structlog

from . import apply as apply_pkg
from .config import Config, load_config, load_profile
from .db import DB
from .filter import passes
from .llm import LLM
from .models import ApplicationRecord, ApplicationStatus, Job, Profile
from .normalize import normalize
from .score import score as score_job
from .sources import fetch_all
from .tailor import tailor

log = structlog.get_logger()


def run(cfg: Config, profile: Profile, dry_run: bool, headless: bool) -> int:
    db = DB(cfg.db_path)
    llm = LLM() if not dry_run or _will_call_llm(cfg) else LLM()

    log.info("fetch.start", sources=[s.type for s in cfg.sources if s.enabled])
    raw_jobs = fetch_all(cfg.sources)
    log.info("fetch.done", count=len(raw_jobs))

    new_jobs: list[Job] = []
    for j in raw_jobs:
        if db.has_job(j.id):
            continue
        j = normalize(j, llm, cfg.models)
        db.upsert_job(j)
        new_jobs.append(j)
    log.info("normalize.done", new=len(new_jobs))

    candidates: list[Job] = []
    for j in new_jobs:
        ok, reason = passes(j, cfg.filters)
        if not ok:
            db.set_status(ApplicationRecord(job_id=j.id, status=ApplicationStatus.FILTERED_OUT, notes=reason))
            continue
        candidates.append(j)
    log.info("filter.done", candidates=len(candidates))

    scored: list[tuple[Job, float]] = []
    for j in candidates:
        s = score_job(j, profile, llm, cfg.models)
        db.save_score(s)
        db.set_status(ApplicationRecord(job_id=j.id, status=ApplicationStatus.SCORED, notes=s.reasoning))
        scored.append((j, s.fit))
    log.info("score.done", scored=len(scored))

    scored.sort(key=lambda t: t[1], reverse=True)

    submitted_today = db.applications_today()
    cap = cfg.thresholds.daily_application_cap

    for j, fit in scored:
        if fit < cfg.thresholds.score_to_tailor:
            continue
        if submitted_today >= cap:
            log.info("cap.reached", cap=cap)
            break

        assets = tailor(j, profile, llm, cfg.models, cfg.artifacts_dir)
        db.set_status(ApplicationRecord(job_id=j.id, status=ApplicationStatus.TAILORED))

        if dry_run or fit < cfg.thresholds.score_to_apply:
            log.info("dry_run_or_below_apply_threshold", job=j.id, fit=fit)
            continue

        record = apply_pkg.apply(j, profile, assets, cfg.artifacts_dir, headless=headless)
        if record.status == ApplicationStatus.SUBMITTED:
            submitted_today += 1
            record.submitted_at = datetime.utcnow()
        db.set_status(record)
        log.info("apply.done", job=j.id, status=record.status.value)

    return 0


def _will_call_llm(cfg: Config) -> bool:
    return True  # every stage past filter uses the LLM


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="config/config.yaml")
    parser.add_argument("--profile", default="config/profile.yaml")
    parser.add_argument("--dry-run", action="store_true", help="fetch + score + tailor; no submit")
    parser.add_argument("--no-headless", action="store_true")
    args = parser.parse_args()

    structlog.configure(processors=[structlog.processors.TimeStamper(fmt="iso"), structlog.dev.ConsoleRenderer()])
    cfg = load_config(args.config)
    profile = load_profile(args.profile)
    return run(cfg, profile, dry_run=args.dry_run, headless=not args.no_headless)


if __name__ == "__main__":
    sys.exit(main())
