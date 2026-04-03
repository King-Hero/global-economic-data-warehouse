from __future__ import annotations

from src.utils.db import get_cursor


def test_connection():
    with get_cursor() as cur:
        cur.execute("SELECT 1;")
        result = cur.fetchone()
        assert result is not None
        assert result[0] == 1


def test_schemas_exist():
    expected = {"staging", "warehouse", "marts"}

    with get_cursor() as cur:
        cur.execute(
            """
            SELECT schema_name
            FROM information_schema.schemata
            WHERE schema_name IN ('staging', 'warehouse', 'marts');
            """
        )
        results = {row[0] for row in cur.fetchall()}

    assert expected.issubset(results)


def test_tables_exist():
    expected = {
        ("staging", "stg_observations"),
        ("warehouse", "dim_country"),
        ("warehouse", "dim_indicator"),
        ("warehouse", "dim_source"),
        ("warehouse", "dim_date"),
        ("warehouse", "fact_macro_observation"),
        ("warehouse", "fact_ingestion_audit"),
    }

    with get_cursor() as cur:
        cur.execute(
            """
            SELECT table_schema, table_name
            FROM information_schema.tables
            WHERE (table_schema = 'staging' AND table_name = 'stg_observations')
               OR (table_schema = 'warehouse' AND table_name IN (
                    'dim_country',
                    'dim_indicator',
                    'dim_source',
                    'dim_date',
                    'fact_macro_observation',
                    'fact_ingestion_audit'
               ));
            """
        )
        results = {(row[0], row[1]) for row in cur.fetchall()}

    assert expected.issubset(results)


def test_fact_has_is_estimate_column():
    with get_cursor() as cur:
        cur.execute(
            """
            SELECT column_name
            FROM information_schema.columns
            WHERE table_schema = 'warehouse'
              AND table_name = 'fact_macro_observation'
              AND column_name = 'is_estimate';
            """
        )
        result = cur.fetchone()

    assert result is not None
    assert result[0] == "is_estimate"


def test_dim_country_has_country_type_column():
    with get_cursor() as cur:
        cur.execute(
            """
            SELECT column_name
            FROM information_schema.columns
            WHERE table_schema = 'warehouse'
              AND table_name = 'dim_country'
              AND column_name = 'country_type';
            """
        )
        result = cur.fetchone()

    assert result is not None
    assert result[0] == "country_type"
