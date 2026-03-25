from __future__ import annotations

import json
import os
import time
from datetime import datetime
from pathlib import Path
from typing import Any

import requests
import yaml

from src.utils.db import get_cursor
from src.utils.logger import get_logger


logger = get_logger(__name__)

BASE_URL = "https://api.stlouisfed.org/fred/series/observations"
RAW_DIR = Path("data/raw")


def load_yaml(path: str) -> dict[str, Any]:
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def get_fred_series_ids() -> list[str]:
    cfg = load_yaml("config/indicators.yaml")
    fred_ids: list[str] = []

    for item in cfg["indicators"]:
        for source in item.get("sources", []):
            if source.get("source_name") == "fred":
                fred_ids.append(source["source_indicator_code"])

    return fred_ids


def get_fred_source_key() -> int | None:
    with get_cursor() as cur:
        cur.execute(
            """
            SELECT source_key
            FROM warehouse.dim_source
            WHERE source_name = 'fred';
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


def fetch_series(session: requests.Session, series_id: str, api_key: str) -> dict[str, Any]:
    params = {
        "series_id": series_id,
        "api_key": api_key,
        "file_type": "json",
        "observation_start": "1995-01-01",
        "sort_order": "asc",
    }

    response = session.get(BASE_URL, params=params, timeout=(15, 90))
    response.raise_for_status()
    return response.json()


def save_raw_json(series_id: str, payload: dict[str, Any]) -> Path:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.utcnow().strftime("%Y%m%d")
    path = RAW_DIR / f"raw_fred_{series_id}_{stamp}.json"

    with path.open("w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)

    return path


def run_ingestion_fred() -> None:
    logger.info("Starting FRED raw ingestion")

    source_key = get_fred_source_key()
    api_key = os.getenv("FRED_API_KEY")
    series_ids = get_fred_series_ids()

    if not api_key:
        logger.error("FRED_API_KEY is missing from environment")

        for series_id in series_ids:
            insert_audit_record(
                source_key=source_key,
                pipeline_stage="INGEST",
                rows_fetched=0,
                rows_staged=None,
                rows_loaded=None,
                rows_rejected=None,
                rows_revised=None,
                status="FAILED",
                error_message="FRED_API_KEY not found",
                duration_seconds=0.0,
            )
        return

    session = requests.Session()

    for series_id in series_ids:
        start_time = time.time()

        try:
            payload = fetch_series(session, series_id, api_key)
            observations = payload.get("observations", [])
            rows_fetched = len(observations)

            save_path = save_raw_json(series_id, payload)
            duration = round(time.time() - start_time, 2)

            logger.info(
                "FRED ingest success | series=%s | rows=%s | file=%s",
                series_id,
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
            logger.error("HTTP error during FRED ingest for %s: %s", series_id, exc)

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
            logger.error("General error during FRED ingest for %s: %s", series_id, exc)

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

    logger.info("FRED raw ingestion complete")


if __name__ == "__main__":
    run_ingestion_fred()
