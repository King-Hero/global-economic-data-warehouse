from __future__ import annotations

from src.utils.db import get_cursor


def test_dim_source_seeded():
    with get_cursor() as cur:
        cur.execute(
            """
            SELECT source_name
            FROM warehouse.dim_source
            ORDER BY source_name;
            """
        )
        rows = [r[0] for r in cur.fetchall()]

    assert len(rows) == 3
    assert set(rows) == {"world_bank", "imf", "fred"}


def test_dim_indicator_seeded():
    with get_cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM warehouse.dim_indicator;")
        count = cur.fetchone()[0]

    assert count == 17


def test_dim_country_seeded():
    with get_cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM warehouse.dim_country;")
        count = cur.fetchone()[0]

        cur.execute(
            """
            SELECT COUNT(*)
            FROM warehouse.dim_country
            WHERE country_type = 'SOVEREIGN';
            """
        )
        sovereign_count = cur.fetchone()[0]

    assert count == 7
    assert sovereign_count == 7


def test_dim_date_populated():
    with get_cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM warehouse.dim_date;")
        count = cur.fetchone()[0]

        cur.execute(
            """
            SELECT COUNT(*)
            FROM warehouse.dim_date
            WHERE date_key = 20230101;
            """
        )
        key_exists = cur.fetchone()[0]

    assert count > 14000
    assert key_exists == 1


def test_stg_observations_loaded():
    with get_cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM staging.stg_observations;")
        count = cur.fetchone()[0]

    assert count > 0


def test_stg_no_invalid_country_codes():
    with get_cursor() as cur:
        cur.execute(
            """
            SELECT COUNT(*)
            FROM staging.stg_observations
            WHERE country_code NOT IN ('USA','GBR','JAM','CAN','DEU','ARE','SGP');
            """
        )
        invalid_count = cur.fetchone()[0]

    assert invalid_count == 0


def test_stg_frequency_is_annual():
    with get_cursor() as cur:
        cur.execute(
            """
            SELECT COUNT(*)
            FROM staging.stg_observations
            WHERE source_name = 'world_bank'
              AND frequency <> 'ANNUAL';
            """
        )
        invalid_count = cur.fetchone()[0]

    assert invalid_count == 0


def test_audit_has_ingest_record():
    with get_cursor() as cur:
        cur.execute(
            """
            SELECT COUNT(*)
            FROM warehouse.fact_ingestion_audit
            WHERE pipeline_stage = 'INGEST'
              AND status IN ('SUCCESS', 'PARTIAL');
            """
        )
        count = cur.fetchone()[0]

    assert count >= 1


def test_audit_has_stage_record():
    with get_cursor() as cur:
        cur.execute(
            """
            SELECT COUNT(*)
            FROM warehouse.fact_ingestion_audit
            WHERE pipeline_stage = 'STAGE'
              AND status IN ('SUCCESS', 'PARTIAL');
            """
        )
        count = cur.fetchone()[0]

    assert count >= 1
