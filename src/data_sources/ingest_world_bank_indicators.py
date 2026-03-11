from pathlib import Path
from datetime import datetime, UTC
from typing import Any
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(PROJECT_ROOT / "src"))

import pandas as pd
import requests

from load_indicator_registry import load_indicator_registry
from load_country_registry import load_country_registry

BASE_URL = "https://api.worldbank.org/v2/country/{country}/indicator/{indicator}"

PROJECT_ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = PROJECT_ROOT / "data" / "raw"
RAW_DIR.mkdir(parents=True, exist_ok=True)

def get_active_countries() -> dict[str, str]:
    registry = load_country_registry()

    required_columns = [
        "country_code",
        "country_name",
        "is_active",
    ]

    missing = [col for col in required_columns if col not in registry.columns]
    if missing:
        raise ValueError(f"Country registry is missing required columns: {missing}")

    registry["country_code"] = registry["country_code"].astype(str).str.strip()
    registry["country_name"] = registry["country_name"].astype(str).str.strip()
    registry["is_active"] = (
        registry["is_active"]
        .astype(str)
        .str.strip()
        .str.upper()
        .isin(["TRUE", "1", "YES", "Y"])
    )

    active_countries = registry[registry["is_active"]].copy()

    if active_countries.empty:
        raise ValueError("No active countries found in country_registry.csv")

    country_map = dict(
        zip(
            active_countries["country_code"],
            active_countries["country_name"],
        )
    )

    print("Countries loaded from registry:")
    for code, name in country_map.items():
        print(f"{code} -> {name}")

    return country_map

def get_world_bank_indicator_map() -> dict[str, str]:
    registry = load_indicator_registry()

    required_columns = [
        "source_system",
        "source_indicator_code",
        "indicator_name",
        "is_active",
    ]

    missing = [col for col in required_columns if col not in registry.columns]
    if missing:
        raise ValueError(f"Indicator registry is missing required columns: {missing}")

    registry["source_system"] = registry["source_system"].astype(str).str.strip()
    registry["indicator_name"] = registry["indicator_name"].astype(str).str.strip()
    registry["source_indicator_code"] = registry["source_indicator_code"].astype(str).str.strip()

    registry["is_active"] = (
        registry["is_active"]
        .astype(str)
        .str.strip()
        .str.upper()
        .isin(["TRUE", "1", "YES", "Y"])
    )

    wb_indicators = registry[
        (registry["source_system"] == "World Bank") &
        (registry["is_active"])
    ].copy()

    if wb_indicators.empty:
        raise ValueError("No active World Bank indicators found in indicator_registry.csv")

    duplicate_codes = wb_indicators["source_indicator_code"][
        wb_indicators["source_indicator_code"].duplicated()
    ]
    if not duplicate_codes.empty:
        raise ValueError(
            f"Duplicate active World Bank indicator codes found: {duplicate_codes.tolist()}"
        )

    indicator_map = dict(
        zip(
            wb_indicators["source_indicator_code"],
            wb_indicators["indicator_name"],
        )
    )

    print("Indicators loaded from registry:")
    for code, name in indicator_map.items():
        print(f"{code} -> {name}")

    return indicator_map


def fetch_indicator_data(country_code: str, indicator_code: str) -> list[dict[str, Any]]:
    page = 1
    rows: list[dict[str, Any]] = []

    while True:
        params = {
            "format": "json",
            "per_page": 1000,
            "page": page,
        }

        url = BASE_URL.format(country=country_code, indicator=indicator_code)
        response = requests.get(url, params=params, timeout=30)
        response.raise_for_status()

        payload = response.json()

        if not isinstance(payload, list) or len(payload) < 2:
            raise ValueError(
                f"Unexpected response structure for {country_code} / {indicator_code}: {payload}"
            )

        metadata = payload[0]
        data_rows = payload[1]

        if not data_rows:
            break

        for row in data_rows:
            rows.append(
                {
                    "source_system": "World Bank",
                    "country_name": row.get("country", {}).get("value"),
                    "country_code": row.get("countryiso3code"),
                    "indicator_name": row.get("indicator", {}).get("value"),
                    "indicator_code": row.get("indicator", {}).get("id"),
                    "date": row.get("date"),
                    "value": row.get("value"),
                    "unit": row.get("unit"),
                    "obs_status": row.get("obs_status"),
                    "decimal": row.get("decimal"),
                    "ingested_at_utc": datetime.now(UTC).isoformat(),
                }
            )

        total_pages = int(metadata.get("pages", 1))
        if page >= total_pages:
            break

        page += 1

    return rows


def build_dataset() -> pd.DataFrame:
    indicator_map = get_world_bank_indicator_map()
    all_rows: list[dict[str, Any]] = []

    country_map = get_active_countries()

    for country_code in country_map:
        for indicator_code in indicator_map:
            print(f"Pulling {country_code} - {indicator_code}")
            rows = fetch_indicator_data(country_code, indicator_code)
            all_rows.extend(rows)

    df = pd.DataFrame(all_rows)

    if df.empty:
        raise ValueError("No data returned from the World Bank API.")

    df["date"] = pd.to_numeric(df["date"], errors="coerce")
    df["value"] = pd.to_numeric(df["value"], errors="coerce")

    df = df.sort_values(
        by=["country_code", "indicator_code", "date"],
        ascending=[True, True, True],
    ).reset_index(drop=True)

    return df


def save_raw_data(df: pd.DataFrame) -> Path:
    timestamp = datetime.now(UTC).strftime("%Y%m%d_%H%M%S")
    output_path = RAW_DIR / f"world_bank_macro_raw_{timestamp}.csv"
    df.to_csv(output_path, index=False)
    return output_path


def main() -> None:
    df = build_dataset()
    output_path = save_raw_data(df)

    print("\nIngestion complete.")
    print(f"Rows pulled: {len(df):,}")
    print(f"File saved to: {output_path}")


if __name__ == "__main__":
    main()
