from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from typing import Iterator, Optional

from .models import ApplicationRecord, ApplicationStatus, Job, Score


SCHEMA = """
CREATE TABLE IF NOT EXISTS jobs (
    id TEXT PRIMARY KEY,
    source TEXT NOT NULL,
    company TEXT NOT NULL,
    title TEXT NOT NULL,
    apply_url TEXT NOT NULL,
    payload JSON NOT NULL,
    fetched_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS applications (
    job_id TEXT PRIMARY KEY REFERENCES jobs(id),
    status TEXT NOT NULL,
    submitted_at TEXT,
    notes TEXT,
    artifacts JSON,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS scores (
    job_id TEXT PRIMARY KEY REFERENCES jobs(id),
    fit REAL NOT NULL,
    payload JSON NOT NULL,
    scored_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS field_map_cache (
    label_hash TEXT PRIMARY KEY,
    profile_field TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_applications_status ON applications(status);
"""


class DB:
    def __init__(self, path: str):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self._path = path
        with self._conn() as c:
            c.executescript(SCHEMA)

    @contextmanager
    def _conn(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self._path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()

    def has_job(self, job_id: str) -> bool:
        with self._conn() as c:
            row = c.execute("SELECT 1 FROM jobs WHERE id = ?", (job_id,)).fetchone()
            return row is not None

    def upsert_job(self, job: Job) -> None:
        with self._conn() as c:
            c.execute(
                """
                INSERT INTO jobs(id, source, company, title, apply_url, payload, fetched_at)
                VALUES(?,?,?,?,?,?,?)
                ON CONFLICT(id) DO UPDATE SET payload=excluded.payload
                """,
                (
                    job.id,
                    job.source,
                    job.company,
                    job.title,
                    str(job.apply_url),
                    job.model_dump_json(),
                    job.fetched_at.isoformat(),
                ),
            )

    def save_score(self, score: Score) -> None:
        with self._conn() as c:
            c.execute(
                """
                INSERT INTO scores(job_id, fit, payload, scored_at)
                VALUES(?,?,?,?)
                ON CONFLICT(job_id) DO UPDATE SET fit=excluded.fit, payload=excluded.payload
                """,
                (score.job_id, score.fit, score.model_dump_json(), datetime.utcnow().isoformat()),
            )

    def set_status(self, record: ApplicationRecord) -> None:
        with self._conn() as c:
            c.execute(
                """
                INSERT INTO applications(job_id, status, submitted_at, notes, artifacts, updated_at)
                VALUES(?,?,?,?,?,?)
                ON CONFLICT(job_id) DO UPDATE SET
                    status=excluded.status,
                    submitted_at=excluded.submitted_at,
                    notes=excluded.notes,
                    artifacts=excluded.artifacts,
                    updated_at=excluded.updated_at
                """,
                (
                    record.job_id,
                    record.status.value,
                    record.submitted_at.isoformat() if record.submitted_at else None,
                    record.notes,
                    json.dumps(record.artifacts),
                    datetime.utcnow().isoformat(),
                ),
            )

    def get_status(self, job_id: str) -> Optional[ApplicationStatus]:
        with self._conn() as c:
            row = c.execute(
                "SELECT status FROM applications WHERE job_id = ?", (job_id,)
            ).fetchone()
            return ApplicationStatus(row["status"]) if row else None

    def applications_today(self) -> int:
        today = datetime.utcnow().date().isoformat()
        with self._conn() as c:
            row = c.execute(
                """
                SELECT COUNT(*) AS n FROM applications
                WHERE status = ? AND substr(submitted_at, 1, 10) = ?
                """,
                (ApplicationStatus.SUBMITTED.value, today),
            ).fetchone()
            return int(row["n"])

    def cached_field_map(self, label_hash: str) -> Optional[str]:
        with self._conn() as c:
            row = c.execute(
                "SELECT profile_field FROM field_map_cache WHERE label_hash = ?", (label_hash,)
            ).fetchone()
            return row["profile_field"] if row else None

    def cache_field_map(self, label_hash: str, profile_field: str) -> None:
        with self._conn() as c:
            c.execute(
                """
                INSERT OR REPLACE INTO field_map_cache(label_hash, profile_field, created_at)
                VALUES(?,?,?)
                """,
                (label_hash, profile_field, datetime.utcnow().isoformat()),
            )
