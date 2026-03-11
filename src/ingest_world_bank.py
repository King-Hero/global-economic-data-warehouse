from __future__ import annotations

from datetime import datetime, UTC
from pathlib import Path
from typing import Any

import pandas as pd
import requests

BASE_URL = "https://api.worldbank.org/v2/country/{country}/indicator/{indicator}"

COUNTRIES = {
    "JAM": "Jamaica",
    "USA": "United States",
    "CAN": "Canada",
    "GBR": "United Kingdom",
    "DEU": "Germany",
}

INDICATORS = {
    "NY.GDP.MKTP.KD.ZG": "GDP growth (annual %)",
    "FP.CPI.TOTL.ZG": "Inflation, consumer prices (annual %)",
    "SL.UEM.TOTL.ZS": "Unemployment, total (% of total labor force)",
}

PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = PROJECT_ROOT / "data" / "raw"
RAW_DIR.mkdir(parents=True, exist_ok=True)


def fetch_indicator_data(country_code: str, indicator_code: str) -> list[dict[str, Any]]:
    """
    Fetch all pages for one country-indicator pair from the World Bank API.
    """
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

        # World Bank JSON structure is typically:
        # [metadata, data_rows]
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
    """
    Pull the selected countries and indicators into one DataFrame.
    """
    all_rows: list[dict[str, Any]] = []

    for country_code in COUNTRIES:
        for indicator_code in INDICATORS:
            print(f"Pulling {country_code} - {indicator_code}")
            rows = fetch_indicator_data(country_code, indicator_code)
            all_rows.extend(rows)

    df = pd.DataFrame(all_rows)

    if df.empty:
        raise ValueError("No data returned from the World Bank API.")

    # Basic cleanup
    df["date"] = pd.to_numeric(df["date"], errors="coerce")
    df["value"] = pd.to_numeric(df["value"], errors="coerce")

    df = df.sort_values(
        by=["country_code", "indicator_code", "date"],
        ascending=[True, True, True],
    ).reset_index(drop=True)

    return df


def save_raw_data(df: pd.DataFrame) -> Path:
    """
    Save the raw combined dataset to CSV.
    """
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