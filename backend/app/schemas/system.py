from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel


class AuditRow(BaseModel):
    run_ts: datetime | None = None
    source_name: str | None = None
    pipeline_stage: str | None = None
    status: str | None = None
    rows_loaded: int | None = None
    rows_rejected: int | None = None
    duration_seconds: float | None = None


class SystemHealthResponse(BaseModel):
    audit_records: int
    sources_seen: int
    latest_run_ts: datetime | None = None
    latest_status: str | None = None
    latest_source: str | None = None
    latest_stage: str | None = None
    latest_duration_seconds: float | None = None
    latest_rows_loaded: int | None = None
    latest_rows_rejected: int | None = None
    recent_audits: list[AuditRow]
