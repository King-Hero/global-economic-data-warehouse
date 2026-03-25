from __future__ import annotations

import json
from datetime import date, datetime
from pathlib import Path
from typing import Any

import yaml

from src.utils.db import get_cursor
from src.utils.logger import get_logger


logger = get_logger(__name__)

RAW_DIR = Path("data/raw")
VALID_COUNTRIES = {"USA", "GBR", "JAM", "CAN", "DEU", "ARE", "SGP"}


def load_yaml(path: str) -> dict[str, Any]:
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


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


def build_wb_mapping() -> dict[str, tuple[str, str, str | None]]:
    cfg = load_yaml("config/indicators.yaml")
    mapping: dict[str, tuple[str, str, str | None]] = {}

    for item in cfg["indicators"]:
        canonical_code = item["canonical_code"]
        canonical_name = item["canonical_name"]
        unit = item.get("unit")

        for source in item.get("sources", []):
            if source.get("source_name") == "world_bank":
                mapping[source["source_indicator_code"]] = (
                    canonical_code,
                    canonical_name,
                    unit,
                )

    return mapping


def get_existing_keys() -> set[tuple[str, str, str, date]]:
    with get_cursor() as cur:
        cur.execute(
            """
            SELECT
                source_name,
                canonical_indicator_code,
                country_code,
                period_date
            FROM staging.stg_observations
            WHERE source_name = 'world_bank';
            """
        )
        rows = cur.fetchall()

    return {(r[0], r[1], r[2], r[3]) for r in rows}


def read_raw_files() -> list[Path]:
    files = sorted(RAW_DIR.glob("raw_world_bank_*.json"))

    latest_by_code: dict[str, Path] = {}

    for path in files:
        parts = path.stem.split("_")
        # raw_world_bank_<WB_CODE>_<YYYYMMDD>
        if len(parts) < 5:
            continue

        source_code = "_".join(parts[3:-1]) if len(parts) > 5 else parts[3]
        file_date = parts[-1]

        current = latest_by_code.get(source_code)
        if current is None:
            latest_by_code[source_code] = path
        else:
            current_date = current.stem.split("_")[-1]
            if file_date > current_date:
                latest_by_code[source_code] = path

    return sorted(latest_by_code.values())


def validate_and_transform(
    raw_rows: list[dict[str, Any]],
    source_indicator_code: str,
    mapping: dict[str, tuple[str, str, str | None]],
    existing_keys: set[tuple[str, str, str, date]],
) -> tuple[list[tuple], int]:
    transformed_rows: list[tuple] = []
    rejected = 0
    seen_in_batch: set[tuple[str, str, str, date]] = set()

    map_row = mapping.get(source_indicator_code)
    if not map_row:
        logger.error("No canonical mapping found for World Bank code %s", source_indicator_code)
        return [], len(raw_rows)

    canonical_indicator_code, canonical_indicator_name, unit = map_row

    for obs in raw_rows:
        try:
            country_code = obs.get("countryiso3code")
            country_name = (obs.get("country") or {}).get("value")
            year_raw = obs.get("date")

            if country_code is None or len(country_code) != 3 or country_code not in VALID_COUNTRIES:
                rejected += 1
                continue

            year = int(year_raw)
            if year < 1990 or year > 2026:
                rejected += 1
                continue

            period_date = date(year, 1, 1)

            if not canonical_indicator_code:
                rejected += 1
                continue

            value_raw = obs.get("value")
            if value_raw is None:
                value = None
            else:
                try:
                    value = float(value_raw)
                except (TypeError, ValueError):
                    rejected += 1
                    continue

            composite_key = (
                "world_bank",
                canonical_indicator_code,
                country_code,
                period_date,
            )

            if composite_key in existing_keys or composite_key in seen_in_batch:
                continue

            transformed_rows.append(
                (
                    "world_bank",
                    source_indicator_code,
                    canonical_indicator_code,
                    canonical_indicator_name,
                    country_code,
                    country_name,
                    period_date,
                    year,
                    "ANNUAL",
                    value,
                    unit,
                    None,   # vintage_ts
                    False,  # is_processed
                )
            )
            seen_in_batch.add(composite_key)

        except Exception:
            rejected += 1

    return transformed_rows, rejected


def insert_staging_rows(rows: list[tuple]) -> int:
    if not rows:
        return 0

    sql = """
        INSERT INTO staging.stg_observations (
            source_name,
            source_indicator_code,
            canonical_indicator_code,
            canonical_indicator_name,
            country_code,
            country_name,
            period_date,
            year,
            frequency,
            value,
            unit,
            vintage_ts,
            is_processed
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s);
    """

    with get_cursor() as cur:
        cur.executemany(sql, rows)

    return len(rows)


def run_staging() -> None:
    logger.info("Starting World Bank staging transform")
    start = time_start = datetime.utcnow()

    source_key = get_world_bank_source_key()
    mapping = build_wb_mapping()
    existing_keys = get_existing_keys()
    raw_files = read_raw_files()

    total_rows_read = 0
    total_rows_inserted = 0
    total_rows_rejected = 0

    try:
        for raw_file in raw_files:
            with raw_file.open("r", encoding="utf-8") as f:
                payload = json.load(f)

            source_indicator_code = payload["source_indicator_code"]
            raw_rows = payload.get("data", [])
            total_rows_read += len(raw_rows)

            transformed_rows, rejected = validate_and_transform(
                raw_rows=raw_rows,
                source_indicator_code=source_indicator_code,
                mapping=mapping,
                existing_keys=existing_keys,
            )

            inserted = insert_staging_rows(transformed_rows)
            total_rows_inserted += inserted
            total_rows_rejected += rejected

            for row in transformed_rows:
                existing_keys.add((row[0], row[2], row[4], row[6]))

            logger.info(
                "Staged World Bank file | file=%s | read=%s | inserted=%s | rejected=%s",
                raw_file.name,
                len(raw_rows),
                inserted,
                rejected,
            )

        duration = round((datetime.utcnow() - start).total_seconds(), 2)

        if total_rows_inserted == 0 and total_rows_rejected > 0:
            status = "FAILED"
        elif total_rows_rejected > 0:
            status = "PARTIAL"
        else:
            status = "SUCCESS"

        insert_audit_record(
            source_key=source_key,
            pipeline_stage="STAGE",
            rows_fetched=total_rows_read,
            rows_staged=total_rows_inserted,
            rows_loaded=None,
            rows_rejected=total_rows_rejected,
            rows_revised=None,
            status=status,
            error_message=None,
            duration_seconds=duration,
        )

        logger.info(
            "World Bank staging complete | fetched=%s | staged=%s | rejected=%s | status=%s",
            total_rows_read,
            total_rows_inserted,
            total_rows_rejected,
            status,
        )

    except Exception as exc:
        duration = round((datetime.utcnow() - start).total_seconds(), 2)
        logger.error("World Bank staging failed: %s", exc)

        insert_audit_record(
            source_key=source_key,
            pipeline_stage="STAGE",
            rows_fetched=total_rows_read,
            rows_staged=total_rows_inserted,
            rows_loaded=None,
            rows_rejected=total_rows_rejected,
            rows_revised=None,
            status="FAILED",
            error_message=str(exc),
            duration_seconds=duration,
        )
        raise


if __name__ == "__main__":
    run_staging()
