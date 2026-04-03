from __future__ import annotations

from src.quality.expectations import run_quality_checks
from src.utils.db import get_cursor


def test_dbt_models_exist_in_db():
    views = [
        "mart_latest_by_country",
        "mart_annual_snapshot",
        "mart_fred_monthly",
        "mart_source_discrepancy",
    ]

    with get_cursor() as cur:
        for view_name in views:
            cur.execute(f"SELECT COUNT(*) FROM marts.{view_name};")
            count = cur.fetchone()[0]
            assert count > 0


def test_dbt_annual_snapshot_no_nulls_on_key_cols():
    with get_cursor() as cur:
        cur.execute(
            """
            SELECT COUNT(*)
            FROM marts.mart_annual_snapshot
            WHERE iso3 IS NULL
               OR canonical_code IS NULL
               OR source_name IS NULL;
            """
        )
        count = cur.fetchone()[0]

    assert count == 0


def test_dbt_source_name_values():
    with get_cursor() as cur:
        cur.execute(
            """
            SELECT DISTINCT source_name
            FROM marts.mart_annual_snapshot
            ORDER BY source_name;
            """
        )
        values = [row[0] for row in cur.fetchall()]

    assert set(values).issubset({"world_bank", "imf", "fred"})


def test_great_expectations_runs():
    assert run_quality_checks() is True


def test_dbt_discrepancy_has_rows():
    with get_cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM marts.mart_source_discrepancy;")
        count = cur.fetchone()[0]

    assert count >= 1


def test_quality_source_name_expectation():
    with get_cursor() as cur:
        cur.execute(
            """
            SELECT COUNT(*)
            FROM staging.stg_observations
            WHERE source_name NOT IN ('world_bank', 'imf', 'fred');
            """
        )
        count = cur.fetchone()[0]

    assert count == 0


def test_quality_country_code_length():
    with get_cursor() as cur:
        cur.execute(
            """
            SELECT COUNT(*)
            FROM staging.stg_observations
            WHERE LENGTH(country_code) <> 3;
            """
        )
        count = cur.fetchone()[0]

    assert count == 0


def test_quality_year_bounds():
    with get_cursor() as cur:
        cur.execute(
            """
            SELECT COUNT(*)
            FROM staging.stg_observations
            WHERE year < 1990 OR year > 2026;
            """
        )
        count = cur.fetchone()[0]

    assert count == 0
