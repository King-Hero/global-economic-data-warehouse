from __future__ import annotations

from app.repositories.base import fetch_all


def get_datamart_rows(mart_name: str, limit: int = 100) -> list[dict]:
    query = f"SELECT * FROM marts.{mart_name} LIMIT %s;"
    return fetch_all(query, (limit,))
