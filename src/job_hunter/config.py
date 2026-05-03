from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, Field

from .models import Profile


class FilterRules(BaseModel):
    locations: list[str] = Field(default_factory=list)
    remote_ok: bool = True
    exclude_keywords: list[str] = Field(default_factory=list)
    require_keywords: list[str] = Field(default_factory=list)
    min_salary: int | None = None
    seniority_allowlist: list[str] = Field(default_factory=list)


class ModelChoices(BaseModel):
    parser: str = "claude-haiku-4-5"
    scorer: str = "claude-haiku-4-5"
    tailor: str = "claude-sonnet-4-6"
    field_mapper: str = "claude-haiku-4-5"


class SourceConfig(BaseModel):
    type: str
    enabled: bool = True
    params: dict[str, Any] = Field(default_factory=dict)


class Thresholds(BaseModel):
    score_to_tailor: float = 0.7
    score_to_apply: float = 0.8
    daily_application_cap: int = 20


class Config(BaseModel):
    sources: list[SourceConfig]
    filters: FilterRules = Field(default_factory=FilterRules)
    models: ModelChoices = Field(default_factory=ModelChoices)
    thresholds: Thresholds = Field(default_factory=Thresholds)
    db_path: str = "artifacts/state.db"
    artifacts_dir: str = "artifacts"


def _read_yaml(path: Path) -> dict:
    with path.open() as f:
        return yaml.safe_load(f) or {}


def load_config(path: str = "config/config.yaml") -> Config:
    return Config.model_validate(_read_yaml(Path(path)))


def load_profile(path: str = "config/profile.yaml") -> Profile:
    return Profile.model_validate(_read_yaml(Path(path)))


def anthropic_api_key() -> str:
    key = os.environ.get("ANTHROPIC_API_KEY")
    if not key:
        raise RuntimeError("ANTHROPIC_API_KEY is not set")
    return key
