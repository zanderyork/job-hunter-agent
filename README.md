# job-hunter-agent

Autonomous job application agent. Pulls listings from ATS sources, ranks them
against your profile, tailors a resume and cover letter, and submits the
application via headless browser.

AI is used only where deterministic code can't do the job: description
parsing fallback, fit scoring, tailoring, and unknown-form-field mapping.
Everything else (fetching, dedup, scheduling, DB, known-field fill) is plain
code.

## Layout

```
src/job_hunter/
  config.py        # load YAML config + profile
  models.py        # pydantic schemas (Job, Application, Profile)
  db.py            # sqlite state: seen jobs, applications, cache
  llm.py           # thin Anthropic client wrapper w/ caching
  sources/         # one module per board (Greenhouse, Lever, Ashby, ...)
  normalize.py     # raw payload -> Job; regex first, LLM fallback
  filter.py        # rule-based prefilter (location, salary, keywords)
  score.py         # AI fit score (Haiku) on filtered jobs
  tailor.py        # AI resume bullets + cover blurb (Sonnet) on top jobs
  apply/           # Playwright per-ATS appliers + generic fallback
  runner.py        # orchestrator entrypoint
config/
  config.yaml      # sources, filters, thresholds, model choices
  profile.yaml     # your resume, links, canned answers
artifacts/         # generated resumes, screenshots, run logs (gitignored)
```

## Run

```
uv sync
playwright install chromium
python -m job_hunter.runner --dry-run    # fetch + score, no submit
python -m job_hunter.runner              # full pipeline
```

## Deploy

Designed to run as a cron job (`runner.py` is idempotent — SQLite tracks
what's been seen and applied). See `deploy/` for examples.
