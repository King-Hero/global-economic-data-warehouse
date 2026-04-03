from __future__ import annotations

from pathlib import Path
from typing import Any
from math import ceil

import pandas as pd
import yaml

from src.utils.db import get_cursor
from src.utils.logger import get_logger


logger = get_logger(__name__)
CONFIG_PATH = Path("config/indicators.yaml")


SOURCE_ROWS = [
    (
        "world_bank",
        "https://api.worldbank.org/v2/",
        1,
        "World Bank Open Data — official development indicators",
    ),
    (
        "imf",
        "https://www.imf.org/external/datamapper/api/v1/",
        1,
        "IMF World Economic Outlook — official macroeconomic projections and actuals",
    ),
    (
        "fred",
        "https://api.stlouisfed.org/fred/",
        1,
        "Federal Reserve Bank of St. Louis — US economic time series",
    ),
]


COUNTRY_ROWS = [
    ("USA", "US", "United States", "SOVEREIGN", "Americas", None, "High income"),
    ("GBR", "GB", "United Kingdom", "SOVEREIGN", "Europe", None, "High income"),
    ("JAM", "JM", "Jamaica", "SOVEREIGN", "Americas", None, "Upper middle income"),
    ("CAN", "CA", "Canada", "SOVEREIGN", "Americas", None, "High income"),
    ("DEU", "DE", "Germany", "SOVEREIGN", "Europe", None, "High income"),
    ("ARE", "AE", "United Arab Emirates", "SOVEREIGN", "Middle East", None, "High income"),
    ("SGP", "SG", "Singapore", "SOVEREIGN", "Asia Pacific", None, "High income"),
]


def load_yaml(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def derive_frequency(canonical_code: str) -> str:
    if canonical_code in {
        "INTEREST_RATE_POLICY",
        "US_CPI_INDEX",
        "US_TREASURY_10Y",
        "US_M2_MONEY_SUPPLY",
    }:
        return "MONTHLY"

    if canonical_code == "US_GDP_NOMINAL_QTR":
        return "QUARTERLY"

    if canonical_code == "YIELD_SPREAD_10Y2Y":
        return "DAILY"

    return "ANNUAL"


def seed_dim_source() -> None:
    sql = """
        INSERT INTO warehouse.dim_source (
            source_name,
            source_url,
            trust_tier,
            description
        )
        VALUES (%s, %s, %s, %s)
        ON CONFLICT (source_name)
        DO UPDATE SET
            source_url = EXCLUDED.source_url,
            trust_tier = EXCLUDED.trust_tier,
            description = EXCLUDED.description;
    """

    with get_cursor() as cur:
        cur.executemany(sql, SOURCE_ROWS)

    logger.info("Seeded dim_source with %s rows", len(SOURCE_ROWS))


def seed_dim_indicator() -> None:
    cfg = load_yaml(CONFIG_PATH)
    indicators = cfg["indicators"]

    rows = []
    for item in indicators:
        rows.append(
            (
                item["canonical_code"],
                item["canonical_name"],
                item.get("category"),
                None,
                item.get("unit"),
                derive_frequency(item["canonical_code"]),
                item.get("higher_is_better"),
                None,
            )
        )

    sql = """
        INSERT INTO warehouse.dim_indicator (
            canonical_code,
            canonical_name,
            category,
            subcategory,
            unit,
            frequency,
            higher_is_better,
            description
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        ON CONFLICT (canonical_code)
        DO UPDATE SET
            canonical_name = EXCLUDED.canonical_name,
            category = EXCLUDED.category,
            subcategory = EXCLUDED.subcategory,
            unit = EXCLUDED.unit,
            frequency = EXCLUDED.frequency,
            higher_is_better = EXCLUDED.higher_is_better,
            description = EXCLUDED.description,
            updated_at = NOW();
    """

    with get_cursor() as cur:
        cur.executemany(sql, rows)

    logger.info("Seeded dim_indicator with %s rows", len(rows))


def seed_dim_country() -> None:
    sql = """
        INSERT INTO warehouse.dim_country (
            iso3,
            iso2,
            country_name,
            country_type,
            region,
            sub_region,
            income_group
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s)
        ON CONFLICT (iso3)
        DO UPDATE SET
            iso2 = EXCLUDED.iso2,
            country_name = EXCLUDED.country_name,
            country_type = EXCLUDED.country_type,
            region = EXCLUDED.region,
            sub_region = EXCLUDED.sub_region,
            income_group = EXCLUDED.income_group,
            updated_at = NOW();
    """

    with get_cursor() as cur:
        cur.executemany(sql, COUNTRY_ROWS)

    logger.info("Seeded dim_country with %s rows", len(COUNTRY_ROWS))


def seed_dim_date(batch_size: int = 1000) -> None:
    dates = pd.date_range(start="1990-01-01", end="2030-12-31", freq="D")

    rows = []
    for dt in dates:
        rows.append(
            (
                int(dt.strftime("%Y%m%d")),
                dt.date(),
                int(dt.year),
                int(dt.quarter),
                int(dt.month),
                dt.strftime("%B"),
                int(dt.day),
                int(dt.weekday() + 1),  # Monday = 1
                dt.strftime("%A"),
                int(dt.isocalendar().week),
                bool(dt.weekday() >= 5),
                bool(dt.month == 12 and dt.day == 31),
            )
        )

    sql = """
        INSERT INTO warehouse.dim_date (
            date_key,
            full_date,
            year,
            quarter,
            month,
            month_name,
            day_of_month,
            day_of_week,
            day_name,
            week_of_year,
            is_weekend,
            is_year_end
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        ON CONFLICT (date_key)
        DO NOTHING;
    """

    total_batches = ceil(len(rows) / batch_size)

    with get_cursor() as cur:
        for i in range(0, len(rows), batch_size):
            batch = rows[i : i + batch_size]
            cur.executemany(sql, batch)
            logger.info(
                "Seeded dim_date batch %s/%s (%s rows)",
                (i // batch_size) + 1,
                total_batches,
                len(batch),
            )

    logger.info("Seeded dim_date with %s rows", len(rows))


def run_seed() -> None:
    logger.info("Starting dimension seeding")
    seed_dim_source()
    seed_dim_indicator()
    seed_dim_country()
    seed_dim_date()
    logger.info("Dimension seeding complete")


if __name__ == "__main__":
    run_seed()
