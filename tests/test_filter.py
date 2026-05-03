from job_hunter.config import FilterRules
from job_hunter.filter import passes
from job_hunter.models import Job


def _job(**kw):
    base = dict(
        id="t:1",
        source="t",
        company="c",
        title="Senior Engineer",
        apply_url="https://example.com/apply",
        description="great job",
    )
    base.update(kw)
    return Job(**base)


def test_excludes_keyword():
    rules = FilterRules(exclude_keywords=["php"])
    ok, _ = passes(_job(description="we use PHP heavily"), rules)
    assert not ok


def test_requires_keyword_missing():
    rules = FilterRules(require_keywords=["python"])
    ok, _ = passes(_job(description="all golang"), rules)
    assert not ok


def test_remote_ok():
    rules = FilterRules(locations=["NYC"], remote_ok=True)
    ok, _ = passes(_job(remote=True, location="Remote"), rules)
    assert ok


def test_min_salary_blocks_low_band():
    rules = FilterRules(min_salary=150_000)
    ok, _ = passes(_job(salary_max=120_000), rules)
    assert not ok


def test_seniority_allowlist():
    rules = FilterRules(seniority_allowlist=["senior", "staff"])
    ok, _ = passes(_job(seniority="junior"), rules)
    assert not ok
