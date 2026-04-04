from __future__ import annotations

from app.repositories.base import fetch_all, fetch_one


def get_countries() -> list[dict]:
    return fetch_all(
        """
        SELECT DISTINCT
            iso3 AS code,
            country_name AS name
        FROM warehouse.dim_country
        ORDER BY country_name;
        """
    )


def get_indicators() -> list[dict]:
    return fetch_all(
        """
        SELECT DISTINCT
            canonical_code AS code,
            canonical_name AS name
        FROM warehouse.dim_indicator
        ORDER BY canonical_name;
        """
    )


def get_country_summary(country_code: str) -> dict | None:
    return fetch_one(
        """
        SELECT
            iso3 AS country_code,
            country_name,
            region,
            income_group
        FROM warehouse.dim_country
        WHERE iso3 = %s;
        """,
        (country_code,),
    )


def get_country_latest_snapshot(country_code: str) -> list[dict]:
    return fetch_all(
        """
        SELECT
            canonical_code,
            canonical_name,
            source_name,
            year,
            value,
            unit,
            is_estimate
        FROM marts.mart_latest_by_country
        WHERE iso3 = %s
        ORDER BY canonical_name, source_name;
        """,
        (country_code,),
    )
