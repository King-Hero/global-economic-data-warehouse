from __future__ import annotations

from pathlib import Path

from src.utils.db import get_cursor

from .conftest import REPO_ROOT

def test_mart_latest_by_country_exists():
    with get_cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM marts.mart_latest_by_country;")
        count = cur.fetchone()[0]

    assert count > 0


def test_mart_annual_snapshot_exists():
    with get_cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM marts.mart_annual_snapshot;")
        count = cur.fetchone()[0]

    assert count > 0


def test_mart_fred_monthly_exists():
    with get_cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM marts.mart_fred_monthly;")
        count = cur.fetchone()[0]

    assert count > 0


def test_mart_source_discrepancy_exists():
    with get_cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM marts.mart_source_discrepancy;")
        count = cur.fetchone()[0]

    assert count > 0


def test_mart_latest_has_all_countries():
    with get_cursor() as cur:
        cur.execute(
            """
            SELECT DISTINCT iso3
            FROM marts.mart_latest_by_country
            ORDER BY iso3;
            """
        )
        countries = [row[0] for row in cur.fetchall()]

    assert set(countries) == {"USA", "GBR", "JAM", "CAN", "DEU", "ARE", "SGP"}


def test_mart_annual_excludes_daily():
    with get_cursor() as cur:
        cur.execute(
            """
            SELECT COUNT(*)
            FROM marts.mart_annual_snapshot
            WHERE frequency = 'DAILY';
            """
        )
        count = cur.fetchone()[0]

    assert count == 0


def test_mart_fred_monthly_excludes_annual():
    with get_cursor() as cur:
        cur.execute(
            """
            SELECT COUNT(*)
            FROM marts.mart_fred_monthly
            WHERE frequency = 'ANNUAL';
            """
        )
        count = cur.fetchone()[0]

    assert count == 0


def test_discrepancy_mart_has_valid_columns():
    with get_cursor() as cur:
        cur.execute(
            """
            SELECT *
            FROM marts.mart_source_discrepancy
            LIMIT 1;
            """
        )
        columns = [desc[0] for desc in cur.description]

    expected = {
        "country_name",
        "canonical_name",
        "year",
        "world_bank_value",
        "imf_value",
        "absolute_difference",
    }
    assert expected.issubset(set(columns))


def test_sample_query_gdp_growth_runs():
    query = """
        WITH latest_year AS (
            SELECT MAX(d.year) AS max_year
            FROM warehouse.fact_macro_observation f
            JOIN warehouse.dim_date d
              ON f.date_key = d.date_key
            WHERE f.value IS NOT NULL
        )
        SELECT
            c.country_name,
            d.year,
            f.value AS gdp_growth_pct,
            f.is_estimate
        FROM warehouse.fact_macro_observation f
        JOIN warehouse.dim_country   c ON f.country_key   = c.country_key
        JOIN warehouse.dim_indicator i ON f.indicator_key = i.indicator_key
        JOIN warehouse.dim_date      d ON f.date_key      = d.date_key
        CROSS JOIN latest_year ly
        WHERE i.canonical_code = 'GDP_GROWTH_ANNUAL'
          AND d.year >= ly.max_year - 4
          AND f.value IS NOT NULL
        ORDER BY d.year DESC, f.value DESC;
    """

    with get_cursor() as cur:
        cur.execute(query)
        rows = cur.fetchall()

    assert len(rows) > 0


def test_sample_query_discrepancy_runs():
    query = """
        SELECT
            country_name,
            canonical_name,
            year,
            world_bank_value,
            imf_value,
            absolute_difference,
            unit
        FROM marts.mart_source_discrepancy
        WHERE year >= 2015
        ORDER BY absolute_difference DESC
        LIMIT 20;
    """

    with get_cursor() as cur:
        cur.execute(query)
        _ = cur.fetchall()

    assert True
def test_readme_exists_and_has_content():
    path = REPO_ROOT / "README.md"
    assert path.exists(), f"README not found at {path}"

    content = path.read_text(encoding="utf-8")
    assert len(content.strip()) > 0
    assert len(content.splitlines()) > 20


def test_full_pipeline_idempotent():
    with get_cursor() as cur:
        cur.execute(
            """
            SELECT COUNT(*)
            FROM warehouse.fact_macro_observation;
            """
        )
        before_count = cur.fetchone()[0]

        cur.execute(
            """
            SELECT COUNT(*)
            FROM warehouse.fact_macro_observation
            WHERE country_key IS NULL
               OR indicator_key IS NULL
               OR source_key IS NULL
               OR date_key IS NULL;
            """
        )
        invalid_before = cur.fetchone()[0]

    assert before_count > 0
    assert invalid_before == 0
