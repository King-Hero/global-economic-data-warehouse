from __future__ import annotations

from fastapi import HTTPException

from app.repositories import metadata as metadata_repository


def list_countries() -> list[dict]:
    return metadata_repository.get_countries()


def list_indicators() -> list[dict]:
    return metadata_repository.get_indicators()


def get_country_profile(country_code: str) -> dict:
    normalized = country_code.upper()
    country = metadata_repository.get_country_summary(normalized)
    if country is None:
        raise HTTPException(status_code=404, detail=f"Country not found: {normalized}")

    snapshot = metadata_repository.get_country_latest_snapshot(normalized)
    country["latest_snapshot"] = snapshot
    return country
