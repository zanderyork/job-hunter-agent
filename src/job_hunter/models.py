from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field, HttpUrl


class ApplicationStatus(str, Enum):
    SEEN = "seen"
    FILTERED_OUT = "filtered_out"
    SCORED = "scored"
    TAILORED = "tailored"
    SUBMITTED = "submitted"
    FAILED = "failed"
    SKIPPED = "skipped"


class Job(BaseModel):
    id: str
    source: str
    company: str
    title: str
    location: Optional[str] = None
    remote: Optional[bool] = None
    salary_min: Optional[int] = None
    salary_max: Optional[int] = None
    seniority: Optional[str] = None
    description: str = ""
    apply_url: HttpUrl
    posted_at: Optional[datetime] = None
    fetched_at: datetime = Field(default_factory=datetime.utcnow)
    raw: dict = Field(default_factory=dict)


class Profile(BaseModel):
    full_name: str
    email: str
    phone: Optional[str] = None
    location: Optional[str] = None
    links: dict[str, str] = Field(default_factory=dict)
    resume_path: str
    summary: str
    experience: list[dict] = Field(default_factory=list)
    skills: list[str] = Field(default_factory=list)
    canned_answers: dict[str, str] = Field(default_factory=dict)
    work_authorization: Optional[str] = None
    target_salary_min: Optional[int] = None


class Score(BaseModel):
    job_id: str
    fit: float
    reasoning: str
    must_haves_met: list[str] = Field(default_factory=list)
    gaps: list[str] = Field(default_factory=list)


class TailoredAssets(BaseModel):
    job_id: str
    resume_path: str
    cover_letter: str
    bullets: list[str]


class ApplicationRecord(BaseModel):
    job_id: str
    status: ApplicationStatus
    submitted_at: Optional[datetime] = None
    notes: str = ""
    artifacts: dict[str, str] = Field(default_factory=dict)
