from job_hunter.normalize import _extract_salary, _extract_seniority, _to_text


def test_extract_salary_dollar_k():
    lo, hi = _extract_salary("Comp: $150k - $200k base")
    assert lo == 150_000 and hi == 200_000


def test_extract_seniority_from_title():
    assert _extract_seniority("Senior Backend Engineer") == "senior"
    assert _extract_seniority("Staff Software Engineer") == "staff"
    assert _extract_seniority("Marketing Coordinator") is None


def test_html_to_text():
    out = _to_text("<p>hello <b>world</b></p>")
    assert "hello" in out and "world" in out
