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

BASE_URL = "https://api.worldbank.org/v2/"
RAW_DIR = Path("data/raw")

TARGET_COUNTRIES = ["USA", "GBR", "JAM", "CAN", "DEU", "ARE", "SGP"]


def load_yaml(path: str) -> dict[str, Any]:
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def get_world_bank_indicator_codes() -> list[str]:
    cfg = load_yaml("config/indicators.yaml")
    wb_codes: list[str] = []

    for item in cfg["indicators"]:
        for source in item.get("sources", []):
            if source.get("source_name") == "world_bank":
                wb_codes.append(source["source_indicator_code"])

    return wb_codes


def get_world_bank_source_key() -> int | None:
    with get_cursor() as cur:
        cur.execute(
            """
            SELECT source_key
            FROM warehouse.dim_source
            WHERE source_name = 'world_bank';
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


def fetch_indicator_data(session: requests.Session, wb_code: str) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    countries = ";".join(TARGET_COUNTRIES)
    current_year = datetime.utcnow().year

    page = 1
    pages = 1
    all_rows: list[dict[str, Any]] = []
    final_metadata: dict[str, Any] = {}

    while page <= pages:
        url = f"{BASE_URL}country/{countries}/indicator/{wb_code}"
        params = {
            "format": "json",
            "per_page": 500,
            "date": f"1995:{current_year}",
            "page": page,
        }

        response = session.get(url, params=params, timeout=(15, 90))
        response.raise_for_status()

        payload = response.json()

        if not isinstance(payload, list) or len(payload) < 2:
            raise ValueError(f"Unexpected payload shape for {wb_code}")

        metadata = payload[0] or {}
        data_rows = payload[1] or []

        pages = int(metadata.get("pages", 1))
        final_metadata = metadata
        all_rows.extend(data_rows)

        page += 1
        time.sleep(0.2)

    return final_metadata, all_rows


def save_raw_json(wb_code: str, metadata: dict[str, Any], data_rows: list[dict[str, Any]]) -> Path:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.utcnow().strftime("%Y%m%d")
    path = RAW_DIR / f"raw_world_bank_{wb_code}_{stamp}.json"

    payload = {
        "source_name": "world_bank",
        "source_indicator_code": wb_code,
        "extracted_at_utc": datetime.utcnow().isoformat(),
        "metadata": metadata,
        "data": data_rows,
    }

    with path.open("w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)

    return path


def run_ingestion() -> None:
    logger.info("Starting World Bank raw ingestion")

    source_key = get_world_bank_source_key()
    indicator_codes = get_world_bank_indicator_codes()

    session = requests.Session()

    for wb_code in indicator_codes:
        start_time = time.time()

        try:
            metadata, rows = fetch_indicator_data(session, wb_code)
            save_path = save_raw_json(wb_code, metadata, rows)
            duration = round(time.time() - start_time, 2)

            logger.info(
                "World Bank ingest success | indicator=%s | rows=%s | file=%s",
                wb_code,
                len(rows),
                save_path.name,
            )

            insert_audit_record(
                source_key=source_key,
                pipeline_stage="INGEST",
                rows_fetched=len(rows),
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
            logger.error("HTTP error during World Bank ingest for %s: %s", wb_code, exc)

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
            logger.error("General error during World Bank ingest for %s: %s", wb_code, exc)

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

    logger.info("World Bank raw ingestion complete")


if __name__ == "__main__":
    run_ingestion()
