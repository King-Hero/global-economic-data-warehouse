from __future__ import annotations

from pathlib import Path

import pandas as pd

from src.utils.db import get_connection


def test_country_overview_query():
    conn = get_connection()
    try:
        df = pd.read_sql(
            """
            SELECT country_name, year, value, source_name, iso3
            FROM marts.mart_annual_snapshot
            WHERE canonical_code = 'GDP_GROWTH_ANNUAL'
              AND value IS NOT NULL;
            """,
            conn,
        )
    finally:
        conn.close()

    assert len(df) > 0
    assert {"country_name", "year", "value", "source_name"}.issubset(df.columns)


def test_discrepancy_query():
    conn = get_connection()
    try:
        df = pd.read_sql(
            """
            SELECT *
            FROM marts.mart_source_discrepancy;
            """,
            conn,
        )
    finally:
        conn.close()

    # Core validation
    assert len(df) > 0
    assert "absolute_difference" in df.columns

    # Structural integrity
    assert df["absolute_difference"].notna().all()
    assert (df["absolute_difference"] >= 0).all()

    # Business integrity
    assert df["world_bank_value"].notna().all()
    assert df["imf_value"].notna().all()

    # Ensure at least SOME real discrepancies exist
    assert (df["absolute_difference"] > 0).sum() > 0


def test_fred_monthly_query():
    conn = get_connection()
    try:
        df = pd.read_sql(
            """
            SELECT *
            FROM marts.mart_fred_monthly
            WHERE canonical_code = 'INTEREST_RATE_POLICY';
            """,
            conn,
        )
    finally:
        conn.close()

    assert len(df) > 12


def test_audit_query():
    conn = get_connection()
    try:
        df = pd.read_sql(
            """
            SELECT
                a.run_ts,
                s.source_name,
                a.pipeline_stage,
                a.status
            FROM warehouse.fact_ingestion_audit a
            LEFT JOIN warehouse.dim_source s
              ON a.source_key = s.source_key
            ORDER BY a.run_ts DESC;
            """,
            conn,
        )
    finally:
        conn.close()

    assert len(df) > 0
    assert {"source_name", "pipeline_stage", "status"}.issubset(df.columns)


def test_all_7_countries_in_overview():
    conn = get_connection()
    try:
        df = pd.read_sql(
            """
            SELECT DISTINCT iso3
            FROM marts.mart_annual_snapshot
            WHERE canonical_code = 'GDP_GROWTH_ANNUAL'
              AND value IS NOT NULL;
            """,
            conn,
        )
    finally:
        conn.close()

    assert set(df["iso3"].tolist()) == {"USA", "GBR", "JAM", "CAN", "DEU", "ARE", "SGP"}

def test_dashboard_file_exists():
    project_root = Path(__file__).resolve().parents[2]
    path = project_root / "frontend" / "dashboard" / "app.py"

    assert path.exists()

    content = path.read_text(encoding="utf-8")
    assert len(content.splitlines()) > 100
    assert path.exists(), f"Dashboard file not found at {path}"
