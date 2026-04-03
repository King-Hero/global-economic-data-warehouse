from __future__ import annotations

from src.utils.db import get_cursor


def test_fact_table_populated():
    with get_cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM warehouse.fact_macro_observation;")
        count = cur.fetchone()[0]

    assert count > 0


def test_fact_row_count_reasonable():
    with get_cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM warehouse.fact_macro_observation;")
        count = cur.fetchone()[0]

    assert count > 200


def test_fact_all_fks_resolve():
    with get_cursor() as cur:
        cur.execute(
            """
            SELECT EXISTS (
                SELECT 1
                FROM warehouse.fact_macro_observation f
                LEFT JOIN warehouse.dim_country c
                  ON f.country_key = c.country_key
                WHERE c.country_key IS NULL
            );
            """
        )
        orphan_country = cur.fetchone()[0]

        cur.execute(
            """
            SELECT EXISTS (
                SELECT 1
                FROM warehouse.fact_macro_observation f
                LEFT JOIN warehouse.dim_indicator i
                  ON f.indicator_key = i.indicator_key
                WHERE i.indicator_key IS NULL
            );
            """
        )
        orphan_indicator = cur.fetchone()[0]

        cur.execute(
            """
            SELECT EXISTS (
                SELECT 1
                FROM warehouse.fact_macro_observation f
                LEFT JOIN warehouse.dim_source s
                  ON f.source_key = s.source_key
                WHERE s.source_key IS NULL
            );
            """
        )
        orphan_source = cur.fetchone()[0]

        cur.execute(
            """
            SELECT EXISTS (
                SELECT 1
                FROM warehouse.fact_macro_observation f
                LEFT JOIN warehouse.dim_date d
                  ON f.date_key = d.date_key
                WHERE d.date_key IS NULL
            );
            """
        )
        orphan_date = cur.fetchone()[0]

    assert orphan_country is False
    assert orphan_indicator is False
    assert orphan_source is False
    assert orphan_date is False


def test_fact_no_future_actuals_from_wb():
    with get_cursor() as cur:
        cur.execute(
            """
            SELECT COUNT(*)
            FROM warehouse.fact_macro_observation f
            JOIN warehouse.dim_source s
              ON f.source_key = s.source_key
            WHERE s.source_name = 'world_bank'
              AND f.is_estimate = TRUE;
            """
        )
        count = cur.fetchone()[0]

    assert count == 0


def test_fact_has_valid_sources():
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

    assert set(sources).issubset({"world_bank", "imf"})
    assert "world_bank" in sources


def test_stg_rows_marked_processed():
    with get_cursor() as cur:
        cur.execute(
            """
            SELECT COUNT(*)
            FROM staging.stg_observations
            WHERE is_processed = FALSE;
            """
        )
        count = cur.fetchone()[0]

    assert count == 0


def test_audit_warehouse_record_exists():
    with get_cursor() as cur:
        cur.execute(
            """
            SELECT COUNT(*)
            FROM warehouse.fact_ingestion_audit
            WHERE pipeline_stage = 'WAREHOUSE'
              AND status IN ('SUCCESS', 'PARTIAL');
            """
        )
        count = cur.fetchone()[0]

    assert count >= 1


def test_sample_query_runs():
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


def test_jamaica_has_data():
    with get_cursor() as cur:
        cur.execute(
            """
            SELECT COUNT(*)
            FROM warehouse.fact_macro_observation f
            JOIN warehouse.dim_country c
              ON f.country_key = c.country_key
            WHERE c.iso3 = 'JAM';
            """
        )
        count = cur.fetchone()[0]

    assert count >= 5


def test_revised_flag_default_false():
    with get_cursor() as cur:
        cur.execute(
            """
            SELECT COUNT(*)
            FROM warehouse.fact_macro_observation
            WHERE is_revised = TRUE;
            """
        )
        count = cur.fetchone()[0]

    assert count == 0

def test_fact_has_valid_sources():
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

    assert set(sources).issubset({"world_bank", "imf", "fred"})
