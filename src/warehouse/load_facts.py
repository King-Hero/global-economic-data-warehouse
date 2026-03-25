from __future__ import annotations

from datetime import datetime
from typing import Any

import pandas as pd

from src.utils.db import get_connection, get_cursor
from src.utils.logger import get_logger


logger = get_logger(__name__)


def get_unprocessed_staging_rows() -> pd.DataFrame:
    query = """
        SELECT
            id,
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
            load_ts,
            is_processed
        FROM staging.stg_observations
        WHERE is_processed = FALSE
        ORDER BY id;
    """

    conn = get_connection()
    try:
        df = pd.read_sql(query, conn)
    finally:
        conn.close()

    if not df.empty:
        df["period_date"] = pd.to_datetime(df["period_date"], errors="coerce")

    return df


def get_dim_country() -> pd.DataFrame:
    conn = get_connection()
    try:
        df = pd.read_sql(
            """
            SELECT
                country_key,
                iso3
            FROM warehouse.dim_country;
            """,
            conn,
        )
    finally:
        conn.close()

    df["iso3"] = df["iso3"].astype(str).str.strip().str.upper()
    return df


def get_dim_indicator() -> pd.DataFrame:
    conn = get_connection()
    try:
        df = pd.read_sql(
            """
            SELECT
                indicator_key,
                canonical_code
            FROM warehouse.dim_indicator;
            """,
            conn,
        )
    finally:
        conn.close()

    df["canonical_code"] = df["canonical_code"].astype(str).str.strip().str.upper()
    return df


def get_dim_source() -> pd.DataFrame:
    conn = get_connection()
    try:
        df = pd.read_sql(
            """
            SELECT
                source_key,
                source_name
            FROM warehouse.dim_source;
            """,
            conn,
        )
    finally:
        conn.close()

    df["source_name"] = df["source_name"].astype(str).str.strip().str.lower()
    return df


def get_dim_date() -> pd.DataFrame:
    conn = get_connection()
    try:
        df = pd.read_sql(
            """
            SELECT
                date_key,
                full_date
            FROM warehouse.dim_date;
            """,
            conn,
        )
    finally:
        conn.close()

    df["full_date"] = pd.to_datetime(df["full_date"], errors="coerce")
    return df


def get_existing_fact_values() -> pd.DataFrame:
    conn = get_connection()
    try:
        df = pd.read_sql(
            """
            SELECT
                country_key,
                indicator_key,
                source_key,
                date_key,
                value
            FROM warehouse.fact_macro_observation;
            """,
            conn,
        )
    finally:
        conn.close()

    return df


def compute_is_estimate(source_name: str, year: int) -> bool:
    current_year = datetime.now().year
    source_name = source_name.lower()

    if source_name == "world_bank":
        return False

    if source_name == "fred":
        return False

    if source_name == "imf":
        return year >= (current_year - 1)

    return False


def build_period_label(frequency: str, period_date: pd.Timestamp) -> str:
    if frequency == "ANNUAL":
        return f"{period_date.year}"

    if frequency == "QUARTERLY":
        quarter = ((period_date.month - 1) // 3) + 1
        return f"{period_date.year}-Q{quarter}"

    if frequency == "MONTHLY":
        return f"{period_date.year}-{period_date.month:02d}"

    if frequency == "DAILY":
        return period_date.strftime("%Y-%m-%d")

    return period_date.strftime("%Y-%m-%d")


def get_source_key_by_name(source_name: str) -> int | None:
    with get_cursor() as cur:
        cur.execute(
            """
            SELECT source_key
            FROM warehouse.dim_source
            WHERE source_name = %s;
            """,
            (source_name,),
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


def run_warehouse_load(batch_size: int = 500) -> None:
    logger.info("Starting warehouse fact load")

    start_time = datetime.now()
    staging_df = get_unprocessed_staging_rows()

    if staging_df.empty:
        logger.warning("No unprocessed staging rows found. Exiting warehouse load cleanly.")
        return

    # Normalize staging keys
    staging_df["source_name_norm"] = staging_df["source_name"].astype(str).str.strip().str.lower()
    staging_df["country_code_norm"] = staging_df["country_code"].astype(str).str.strip().str.upper()
    staging_df["canonical_indicator_code_norm"] = (
        staging_df["canonical_indicator_code"].astype(str).str.strip().str.upper()
    )
    staging_df["date_key"] = staging_df["period_date"].dt.strftime("%Y%m%d").astype(int)

    # Load dimensions
    dim_country = get_dim_country().rename(columns={"iso3": "country_code_norm"})
    dim_indicator = get_dim_indicator().rename(columns={"canonical_code": "canonical_indicator_code_norm"})
    dim_source = get_dim_source().rename(columns={"source_name": "source_name_norm"})
    dim_date = get_dim_date()
    dim_date["date_key"] = dim_date["date_key"].astype(int)

    # Merge to resolve surrogate keys
    merged = staging_df.merge(
        dim_country,
        on="country_code_norm",
        how="left",
    ).merge(
        dim_indicator,
        on="canonical_indicator_code_norm",
        how="left",
    ).merge(
        dim_source,
        on="source_name_norm",
        how="left",
    ).merge(
        dim_date[["date_key"]],
        on="date_key",
        how="left",
    )

    # Identify rejects
    reject_mask = (
        merged["country_key"].isna()
        | merged["indicator_key"].isna()
        | merged["source_key"].isna()
        | merged["date_key"].isna()
    )

    rejected_df = merged[reject_mask].copy()
    accepted_df = merged[~reject_mask].copy()

    for _, row in rejected_df.iterrows():
        failed_keys = []
        if pd.isna(row["country_key"]):
            failed_keys.append("country_key")
        if pd.isna(row["indicator_key"]):
            failed_keys.append("indicator_key")
        if pd.isna(row["source_key"]):
            failed_keys.append("source_key")
        if pd.isna(row["date_key"]):
            failed_keys.append("date_key")

        logger.warning(
            "Rejected staging row | stg_id=%s | source=%s | country=%s | indicator=%s | failed=%s",
            row["id"],
            row["source_name"],
            row["country_code"],
            row["canonical_indicator_code"],
            ",".join(failed_keys),
        )

    # Existing facts for revision detection
    existing_fact_df = get_existing_fact_values()
    rows_revised = 0

    accepted_df["country_key"] = accepted_df["country_key"].astype(int)
    accepted_df["indicator_key"] = accepted_df["indicator_key"].astype(int)
    accepted_df["source_key"] = accepted_df["source_key"].astype(int)
    accepted_df["date_key"] = accepted_df["date_key"].astype(int)

    if not existing_fact_df.empty:
        accepted_df = accepted_df.merge(
            existing_fact_df.rename(columns={"value": "existing_value"}),
            on=["country_key", "indicator_key", "source_key", "date_key"],
            how="left",
        )
        rows_revised = int(
            accepted_df[
                accepted_df["existing_value"].notna()
                & (accepted_df["existing_value"] != accepted_df["value"])
            ].shape[0]
        )
    else:
        accepted_df["existing_value"] = None

    # Build insert rows
    resolved_rows = []
    resolved_stg_ids = []

    for _, row in accepted_df.iterrows():
        is_estimate = compute_is_estimate(str(row["source_name"]), int(row["year"]))
        period_label = build_period_label(str(row["frequency"]), pd.Timestamp(row["period_date"]))

        resolved_rows.append(
            (
                int(row["country_key"]),
                int(row["indicator_key"]),
                int(row["source_key"]),
                int(row["date_key"]),
                row["frequency"],
                period_label,
                row["value"],
                row["unit"],
                is_estimate,
                row["vintage_ts"],
                datetime.now(),
                int(row["id"]),
                False,
            )
        )
        resolved_stg_ids.append(int(row["id"]))

    rows_fetched = int(len(staging_df))
    rows_loaded = 0
    rows_rejected = int(len(rejected_df))

    upsert_sql = """
        INSERT INTO warehouse.fact_macro_observation (
            country_key,
            indicator_key,
            source_key,
            date_key,
            frequency,
            period_label,
            value,
            unit,
            is_estimate,
            vintage_ts,
            load_ts,
            stg_id,
            is_revised
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        ON CONFLICT (country_key, indicator_key, source_key, date_key)
        DO UPDATE SET
            frequency = EXCLUDED.frequency,
            period_label = EXCLUDED.period_label,
            value = EXCLUDED.value,
            unit = EXCLUDED.unit,
            is_estimate = EXCLUDED.is_estimate,
            vintage_ts = EXCLUDED.vintage_ts,
            is_revised = CASE
                WHEN warehouse.fact_macro_observation.value IS DISTINCT FROM EXCLUDED.value
                    THEN TRUE
                ELSE warehouse.fact_macro_observation.is_revised
            END,
            load_ts = EXCLUDED.load_ts,
            stg_id = EXCLUDED.stg_id;
    """

    try:
        if resolved_rows:
            with get_cursor() as cur:
                for i in range(0, len(resolved_rows), batch_size):
                    batch_rows = resolved_rows[i : i + batch_size]
                    batch_ids = resolved_stg_ids[i : i + batch_size]

                    cur.executemany(upsert_sql, batch_rows)
                    rows_loaded += len(batch_rows)

                    cur.execute(
                        """
                        UPDATE staging.stg_observations
                        SET is_processed = TRUE
                        WHERE id = ANY(%s);
                        """,
                        (batch_ids,),
                    )

        duration_seconds = round((datetime.now() - start_time).total_seconds(), 2)

        if rows_loaded == 0:
            status = "FAILED"
        elif rows_rejected > 0:
            status = "PARTIAL"
        else:
            status = "SUCCESS"

        error_message = None
        if status in {"PARTIAL", "FAILED"}:
            error_message = (
                f"{rows_rejected} rows rejected during warehouse load due to surrogate key resolution failures."
            )

        source_name = str(staging_df["source_name"].mode().iloc[0]).strip().lower()
        source_key = get_source_key_by_name(source_name)

        insert_audit_record(
            source_key=source_key,
            pipeline_stage="WAREHOUSE",
            rows_fetched=rows_fetched,
            rows_staged=None,
            rows_loaded=rows_loaded,
            rows_rejected=rows_rejected,
            rows_revised=rows_revised,
            status=status,
            error_message=error_message,
            duration_seconds=duration_seconds,
        )

        logger.info(
            "Warehouse load complete | fetched=%s | loaded=%s | rejected=%s | revised=%s | status=%s",
            rows_fetched,
            rows_loaded,
            rows_rejected,
            rows_revised,
            status,
        )

    except Exception as exc:
        duration_seconds = round((datetime.now() - start_time).total_seconds(), 2)

        source_name = str(staging_df["source_name"].mode().iloc[0]).strip().lower()
        source_key = get_source_key_by_name(source_name)

        insert_audit_record(
            source_key=source_key,
            pipeline_stage="WAREHOUSE",
            rows_fetched=rows_fetched,
            rows_staged=None,
            rows_loaded=rows_loaded,
            rows_rejected=rows_rejected,
            rows_revised=rows_revised,
            status="FAILED",
            error_message=str(exc),
            duration_seconds=duration_seconds,
        )

        logger.error("Warehouse load failed: %s", exc)
        raise


if __name__ == "__main__":
    run_warehouse_load()
