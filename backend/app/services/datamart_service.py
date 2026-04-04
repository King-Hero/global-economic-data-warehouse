from __future__ import annotations

from fastapi import HTTPException

from app.core.config import settings
from app.repositories import datamarts as datamart_repository


def get_datamart(mart_name: str, limit: int = 100) -> dict:
    if mart_name not in settings.supported_datamarts:
        raise HTTPException(status_code=404, detail=f"Unsupported datamart: {mart_name}")

    rows = datamart_repository.get_datamart_rows(mart_name, limit=limit)
    return {
        "mart_name": mart_name,
        "row_count": len(rows),
        "rows": rows,
    }
