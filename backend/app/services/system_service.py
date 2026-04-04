from __future__ import annotations

from app.repositories import system as system_repository


def get_system_health(limit: int = 25) -> dict:
    payload = system_repository.get_latest_system_health()
    payload["recent_audits"] = system_repository.get_recent_audit_rows(limit=limit)
    return payload
