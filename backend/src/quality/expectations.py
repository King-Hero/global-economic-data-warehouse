from __future__ import annotations

import pandas as pd

from src.utils.db import get_connection
from src.utils.logger import get_logger


logger = get_logger(__name__)


VALID_SOURCES = {"world_bank", "imf", "fred"}
VALID_FREQUENCIES = {"ANNUAL", "MONTHLY", "QUARTERLY", "DAILY"}
VALID_COUNTRIES = {"USA", "GBR", "JAM", "CAN", "DEU", "ARE", "SGP"}


def _check_required_columns(df: pd.DataFrame, required_columns: list[str]) -> bool:
    missing = [col for col in required_columns if col not in df.columns]
    if missing:
        logger.error("Missing required columns: %s", missing)
        return False
    return True


def _check_sources(df: pd.DataFrame) -> bool:
    invalid = df.loc[~df["source_name"].isin(VALID_SOURCES), "source_name"].dropna().unique().tolist()
    if invalid:
        logger.error("Invalid source_name values found: %s", invalid)
        return False
    return True


def _check_frequencies(df: pd.DataFrame) -> bool:
    invalid = df.loc[~df["frequency"].isin(VALID_FREQUENCIES), "frequency"].dropna().unique().tolist()
    if invalid:
        logger.error("Invalid frequency values found: %s", invalid)
        return False
    return True


def _check_country_codes(df: pd.DataFrame) -> bool:
    invalid = df.loc[~df["country_code"].isin(VALID_COUNTRIES), "country_code"].dropna().unique().tolist()
    if invalid:
        logger.error("Invalid country_code values found: %s", invalid)
        return False

    bad_length = df.loc[df["country_code"].astype(str).str.len() != 3, "country_code"].dropna().unique().tolist()
    if bad_length:
        logger.error("Country codes with invalid length found: %s", bad_length)
        return False

    return True


def _check_year_bounds(df: pd.DataFrame) -> bool:
    year_series = pd.to_numeric(df["year"], errors="coerce")
    invalid_count = ((year_series < 1990) | (year_series > 2026) | year_series.isna()).sum()
    if invalid_count > 0:
        logger.error("Invalid year values found: %s rows", int(invalid_count))
        return False
    return True


def _check_not_null(df: pd.DataFrame, cols: list[str]) -> bool:
    failures = {}
    for col in cols:
        null_count = int(df[col].isna().sum())
        if null_count > 0:
            failures[col] = null_count

    if failures:
        logger.error("Null violations found: %s", failures)
        return False
    return True


def run_quality_checks() -> bool:
    logger.info("Running internal quality checks against staging.stg_observations")

    conn = get_connection()
    try:
        df = pd.read_sql(
            """
            SELECT
                source_name,
                canonical_indicator_code,
                country_code,
                period_date,
                year,
                value,
                frequency
            FROM staging.stg_observations;
            """,
            conn,
        )
    finally:
        conn.close()

    if df.empty:
        logger.warning("No staging rows found for quality checks")
        return False

    required_columns = [
        "source_name",
        "canonical_indicator_code",
        "country_code",
        "period_date",
        "year",
        "value",
        "frequency",
    ]

    checks = [
        ("required_columns", _check_required_columns(df, required_columns)),
        ("valid_sources", _check_sources(df)),
        ("valid_frequencies", _check_frequencies(df)),
        ("valid_country_codes", _check_country_codes(df)),
        ("valid_year_bounds", _check_year_bounds(df)),
        ("not_null_source_name", _check_not_null(df, ["source_name"])),
        ("not_null_canonical_indicator_code", _check_not_null(df, ["canonical_indicator_code"])),
    ]

    passed = sum(1 for _, ok in checks if ok)
    failed_checks = [name for name, ok in checks if not ok]

    logger.info("Quality checks summary | passed=%s | failed=%s", passed, len(failed_checks))

    if failed_checks:
        logger.error("Failed quality checks: %s", failed_checks)

    return len(failed_checks) == 0


if __name__ == "__main__":
    ok = run_quality_checks()
    print(f"quality_checks_passed={ok}")
