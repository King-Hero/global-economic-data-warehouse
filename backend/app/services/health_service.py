from __future__ import annotations

from app.core.config import settings
from src.utils.db import get_cursor


def get_health_status() -> dict:
    database_status = "unreachable"
    with get_cursor() as cur:
        cur.execute("SELECT 1;")
        result = cur.fetchone()
        if result and result[0] == 1:
            database_status = "ok"

    return {
        "status": "ok",
        "database": database_status,
        "service": settings.app_name,
        "version": settings.app_version,
    }
