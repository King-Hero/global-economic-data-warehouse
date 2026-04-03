from __future__ import annotations

import json
import time
from datetime import datetime
from pathlib import Path
from typing import Any

import requests
import yaml

from src.utils.db import get_cursor
from src.utils.logger import get_logger


logger = get_logger(__name__)

BASE_URL = "https://www.imf.org/external/datamapper/api/v1/"
RAW_DIR = Path("data/raw")
IMF_COUNTRIES = ["US", "GB", "JM", "CA", "DE", "AE", "SG"]


def load_yaml(path: str) -> dict[str, Any]:
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def get_imf_indicator_codes() -> list[str]:
    cfg = load_yaml("config/indicators.yaml")
    imf_codes: list[str] = []

    for item in cfg["indicators"]:
        for source in item.get("sources", []):
            if source.get("source_name") == "imf":
                imf_codes.append(source["source_indicator_code"])

    return imf_codes


def get_imf_source_key() -> int | None:
    with get_cursor() as cur:
        cur.execute(
            """
            SELECT source_key
            FROM warehouse.dim_source
            WHERE source_name = 'imf';
            """
        )
        row = cur.fetchone()

    return row[0] if row else None


def insert_audit_record(
    source_key: int | None,
    pipeline_stage: str,
    rows_fetched: int | None,
    rows_staged: int | None,
    rows_loaded: int | None,
    rows_rejected: int | None,
    rows_revised: int | None,
    status: str,
    error_message: str | None,
    duration_seconds: float,
) -> None:
    with get_cursor() as cur:
        cur.execute(
            """
            INSERT INTO warehouse.fact_ingestion_audit (
                source_key,
                pipeline_stage,
                rows_fetched,
                rows_staged,
                rows_loaded,
                rows_rejected,
                rows_revised,
                status,
                error_message,
                duration_seconds
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s);
            """,
            (
                source_key,
                pipeline_stage,
                rows_fetched,
                rows_staged,
                rows_loaded,
                rows_rejected,
                rows_revised,
                status,
                error_message,
                duration_seconds,
            ),
        )


def build_periods() -> str:
    return ",".join(str(y) for y in range(1995, 2026))


def fetch_indicator_data(session: requests.Session, imf_code: str) -> tuple[dict[str, Any], int]:
    countries_path = "/".join(IMF_COUNTRIES)
    periods = build_periods()
    url = f"{BASE_URL}{imf_code}/{countries_path}?periods={periods}"

    response = session.get(url, timeout=(15, 90))
    response.raise_for_status()

    payload = response.json()
    values = payload.get("values", {}).get(imf_code, {})

    non_null_count = 0
    for country_code, year_map in values.items():
        if isinstance(year_map, dict):
            for _, val in year_map.items():
                if val is not None:
                    non_null_count += 1

    return payload, non_null_count


def save_raw_json(imf_code: str, payload: dict[str, Any]) -> Path:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.utcnow().strftime("%Y%m%d")
    path = RAW_DIR / f"raw_imf_{imf_code}_{stamp}.json"

    with path.open("w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)

    return path


def run_ingestion_imf() -> None:
    logger.info("Starting IMF raw ingestion")

    source_key = get_imf_source_key()
    indicator_codes = get_imf_indicator_codes()
    session = requests.Session()

    for imf_code in indicator_codes:
        start_time = time.time()

        try:
            payload, rows_fetched = fetch_indicator_data(session, imf_code)
            save_path = save_raw_json(imf_code, payload)
            duration = round(time.time() - start_time, 2)

            logger.info(
                "IMF ingest success | indicator=%s | rows=%s | file=%s",
                imf_code,
                rows_fetched,
                save_path.name,
            )

            insert_audit_record(
                source_key=source_key,
                pipeline_stage="INGEST",
                rows_fetched=rows_fetched,
                rows_staged=None,
                rows_loaded=None,
                rows_rejected=None,
                rows_revised=None,
                status="SUCCESS",
                error_message=None,
                duration_seconds=duration,
            )

        except requests.HTTPError as exc:
            duration = round(time.time() - start_time, 2)
            logger.error("HTTP error during IMF ingest for %s: %s", imf_code, exc)

            insert_audit_record(
                source_key=source_key,
                pipeline_stage="INGEST",
                rows_fetched=0,
                rows_staged=None,
                rows_loaded=None,
                rows_rejected=None,
                rows_revised=None,
                status="FAILED",
                error_message=str(exc),
                duration_seconds=duration,
            )

        except Exception as exc:
            duration = round(time.time() - start_time, 2)
            logger.error("General error during IMF ingest for %s: %s", imf_code, exc)

            insert_audit_record(
                source_key=source_key,
                pipeline_stage="INGEST",
                rows_fetched=0,
                rows_staged=None,
                rows_loaded=None,
                rows_rejected=None,
                rows_revised=None,
                status="FAILED",
                error_message=str(exc),
                duration_seconds=duration,
            )

    logger.info("IMF raw ingestion complete")


if __name__ == "__main__":
    run_ingestion_imf()
