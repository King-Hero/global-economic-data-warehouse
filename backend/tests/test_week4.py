from __future__ import annotations

from pathlib import Path
from datetime import datetime,UTC

from src.utils.db import get_cursor


RAW_DIR = Path(__file__).resolve().parents[1] / "data" / "raw"


def test_imf_raw_files_exist():
    files = list(RAW_DIR.glob("raw_imf_*.json"))
    assert len(files) >= 7


def test_imf_staging_rows_loaded():
    with get_cursor() as cur:
        cur.execute(
            """
            SELECT COUNT(*)
            FROM staging.stg_observations
            WHERE source_name = 'imf';
            """
        )
        count = cur.fetchone()[0]

    assert count > 0


def test_imf_country_codes_are_iso3():
    with get_cursor() as cur:
        cur.execute(
            """
            SELECT COUNT(*)
            FROM staging.stg_observations
            WHERE source_name = 'imf'
              AND country_code NOT IN ('USA','GBR','JAM','CAN','DEU','ARE','SGP');
            """
        )
        invalid_count = cur.fetchone()[0]

    assert invalid_count == 0


def test_imf_frequency_is_annual():
    with get_cursor() as cur:
        cur.execute(
            """
            SELECT COUNT(*)
            FROM staging.stg_observations
            WHERE source_name = 'imf'
              AND frequency <> 'ANNUAL';
            """
        )
        invalid_count = cur.fetchone()[0]

    assert invalid_count == 0


def test_imf_fact_rows_loaded():
    with get_cursor() as cur:
        cur.execute(
            """
            SELECT COUNT(*)
            FROM warehouse.fact_macro_observation f
            JOIN warehouse.dim_source s
              ON f.source_key = s.source_key
            WHERE s.source_name = 'imf';
            """
        )
        count = cur.fetchone()[0]

    assert count > 0


def test_imf_projections_flagged():
    current_year = datetime.now(UTC).year

    with get_cursor() as cur:
        cur.execute(
            """
            SELECT COUNT(*)
            FROM warehouse.fact_macro_observation f
            JOIN warehouse.dim_source s
              ON f.source_key = s.source_key
            JOIN warehouse.dim_date d
              ON f.date_key = d.date_key
            WHERE s.source_name = 'imf'
              AND d.year >= %s
              AND f.is_estimate = TRUE;
            """,
            (current_year - 1,),
        )
        count = cur.fetchone()[0]

    assert count > 0


def test_imf_actuals_not_flagged():
    with get_cursor() as cur:
        cur.execute(
            """
            SELECT COUNT(*)
            FROM warehouse.fact_macro_observation f
            JOIN warehouse.dim_source s
              ON f.source_key = s.source_key
            JOIN warehouse.dim_date d
              ON f.date_key = d.date_key
            WHERE s.source_name = 'imf'
              AND d.year <= 2023
              AND f.is_estimate = TRUE;
            """
        )
        count = cur.fetchone()[0]

    assert count == 0


def test_imf_fiscal_balance_present():
    with get_cursor() as cur:
        cur.execute(
            """
            SELECT COUNT(*)
            FROM warehouse.fact_macro_observation f
            JOIN warehouse.dim_indicator i
              ON f.indicator_key = i.indicator_key
            WHERE i.canonical_code = 'FISCAL_BALANCE_PCT_GDP';
            """
        )
        count = cur.fetchone()[0]

    assert count > 0


def test_imf_public_debt_present():
    with get_cursor() as cur:
        cur.execute(
            """
            SELECT COUNT(*)
            FROM warehouse.fact_macro_observation f
            JOIN warehouse.dim_indicator i
              ON f.indicator_key = i.indicator_key
            WHERE i.canonical_code = 'GROSS_PUBLIC_DEBT_PCT_GDP';
            """
        )
        count = cur.fetchone()[0]

    assert count > 0


def test_imf_audit_records_exist():
    with get_cursor() as cur:
        cur.execute(
            """
            SELECT COUNT(*)
            FROM warehouse.fact_ingestion_audit a
            JOIN warehouse.dim_source s
              ON a.source_key = s.source_key
            WHERE s.source_name = 'imf'
              AND a.pipeline_stage = 'INGEST'
              AND a.status IN ('SUCCESS', 'PARTIAL', 'FAILED');
            """
        )
        ingest_count = cur.fetchone()[0]

        cur.execute(
            """
            SELECT COUNT(*)
            FROM warehouse.fact_ingestion_audit a
            JOIN warehouse.dim_source s
              ON a.source_key = s.source_key
            WHERE s.source_name = 'imf'
              AND a.pipeline_stage = 'STAGE'
              AND a.status IN ('SUCCESS', 'PARTIAL', 'FAILED');
            """
        )
        stage_count = cur.fetchone()[0]

    assert ingest_count >= 1
    assert stage_count >= 1
