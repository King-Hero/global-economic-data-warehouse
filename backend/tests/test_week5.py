from __future__ import annotations

from pathlib import Path

from src.utils.db import get_cursor


RAW_DIR = Path(__file__).resolve().parents[1] / "data" / "raw"


def test_fred_raw_files_exist():
    files = list(RAW_DIR.glob("raw_fred_*.json"))
    assert len(files) >= 6


def test_fred_staging_rows_loaded():
    with get_cursor() as cur:
        cur.execute(
            """
            SELECT COUNT(*)
            FROM staging.stg_observations
            WHERE source_name = 'fred';
            """
        )
        count = cur.fetchone()[0]

    assert count > 0


def test_fred_country_is_usa():
    with get_cursor() as cur:
        cur.execute(
            """
            SELECT COUNT(*)
            FROM staging.stg_observations
            WHERE source_name = 'fred'
              AND country_code <> 'USA';
            """
        )
        invalid_count = cur.fetchone()[0]

    assert invalid_count == 0


def test_fred_frequencies_correct():
    with get_cursor() as cur:
        cur.execute(
            """
            SELECT DISTINCT frequency
            FROM staging.stg_observations
            WHERE source_name = 'fred';
            """
        )
        freqs = {row[0] for row in cur.fetchall()}

    assert {"MONTHLY", "QUARTERLY", "DAILY"}.issubset(freqs)


def test_fred_no_dot_values():
    with get_cursor() as cur:
        cur.execute(
            """
            SELECT COUNT(*)
            FROM staging.stg_observations
            WHERE source_name = 'fred'
              AND value::text = '.';
            """
        )
        count = cur.fetchone()[0]

    assert count == 0


def test_fred_fact_rows_loaded():
    with get_cursor() as cur:
        cur.execute(
            """
            SELECT COUNT(*)
            FROM warehouse.fact_macro_observation f
            JOIN warehouse.dim_source s
              ON f.source_key = s.source_key
            WHERE s.source_name = 'fred';
            """
        )
        count = cur.fetchone()[0]

    assert count > 0


def test_fred_no_estimates():
    with get_cursor() as cur:
        cur.execute(
            """
            SELECT COUNT(*)
            FROM warehouse.fact_macro_observation f
            JOIN warehouse.dim_source s
              ON f.source_key = s.source_key
            WHERE s.source_name = 'fred'
              AND f.is_estimate = TRUE;
            """
        )
        count = cur.fetchone()[0]

    assert count == 0


def test_fred_daily_series_present():
    with get_cursor() as cur:
        cur.execute(
            """
            SELECT COUNT(*)
            FROM warehouse.fact_macro_observation f
            JOIN warehouse.dim_indicator i
              ON f.indicator_key = i.indicator_key
            WHERE i.canonical_code = 'YIELD_SPREAD_10Y2Y'
              AND f.frequency = 'DAILY';
            """
        )
        count = cur.fetchone()[0]

    assert count > 0


def test_fred_quarterly_series_present():
    with get_cursor() as cur:
        cur.execute(
            """
            SELECT COUNT(*)
            FROM warehouse.fact_macro_observation f
            JOIN warehouse.dim_indicator i
              ON f.indicator_key = i.indicator_key
            WHERE i.canonical_code = 'US_GDP_NOMINAL_QTR'
              AND f.frequency = 'QUARTERLY';
            """
        )
        count = cur.fetchone()[0]

    assert count > 0


def test_three_sources_in_fact():
    with get_cursor() as cur:
        cur.execute(
            """
            SELECT DISTINCT s.source_name
            FROM warehouse.fact_macro_observation f
            JOIN warehouse.dim_source s
              ON f.source_key = s.source_key
            ORDER BY s.source_name;
            """
        )
        sources = [row[0] for row in cur.fetchall()]

    assert set(sources) == {"world_bank", "imf", "fred"}


def test_total_fact_rows_substantial():
    with get_cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM warehouse.fact_macro_observation;")
        count = cur.fetchone()[0]

    assert count > 2000


def test_fred_audit_records_exist():
    with get_cursor() as cur:
        cur.execute(
            """
            SELECT COUNT(*)
            FROM warehouse.fact_ingestion_audit a
            JOIN warehouse.dim_source s
              ON a.source_key = s.source_key
            WHERE s.source_name = 'fred'
              AND a.pipeline_stage = 'INGEST';
            """
        )
        ingest_count = cur.fetchone()[0]

        cur.execute(
            """
            SELECT COUNT(*)
            FROM warehouse.fact_ingestion_audit a
            JOIN warehouse.dim_source s
              ON a.source_key = s.source_key
            WHERE s.source_name = 'fred'
              AND a.pipeline_stage = 'STAGE';
            """
        )
        stage_count = cur.fetchone()[0]

    assert ingest_count >= 1
    assert stage_count >= 1
