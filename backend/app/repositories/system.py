from __future__ import annotations

from app.repositories.base import fetch_all, fetch_one


def get_latest_system_health() -> dict:
    summary = fetch_one(
        """
        SELECT
            COUNT(*) AS audit_records,
            COUNT(DISTINCT s.source_name) AS sources_seen,
            MAX(a.run_ts) AS latest_run_ts
        FROM warehouse.fact_ingestion_audit a
        LEFT JOIN warehouse.dim_source s
          ON a.source_key = s.source_key;
        """
    ) or {}

    latest = fetch_one(
        """
        SELECT
            a.run_ts,
            s.source_name,
            a.pipeline_stage,
            a.status,
            a.duration_seconds,
            a.rows_loaded,
            a.rows_rejected
        FROM warehouse.fact_ingestion_audit a
        LEFT JOIN warehouse.dim_source s
          ON a.source_key = s.source_key
        ORDER BY a.run_ts DESC
        LIMIT 1;
        """
    ) or {}

    return {
        "audit_records": int(summary.get("audit_records", 0) or 0),
        "sources_seen": int(summary.get("sources_seen", 0) or 0),
        "latest_run_ts": summary.get("latest_run_ts"),
        "latest_status": latest.get("status"),
        "latest_source": latest.get("source_name"),
        "latest_stage": latest.get("pipeline_stage"),
        "latest_duration_seconds": latest.get("duration_seconds"),
        "latest_rows_loaded": latest.get("rows_loaded"),
        "latest_rows_rejected": latest.get("rows_rejected"),
    }


def get_recent_audit_rows(limit: int = 25) -> list[dict]:
    return fetch_all(
        """
        SELECT
            a.run_ts,
            s.source_name,
            a.pipeline_stage,
            a.status,
            a.rows_loaded,
            a.rows_rejected,
            a.duration_seconds
        FROM warehouse.fact_ingestion_audit a
        LEFT JOIN warehouse.dim_source s
          ON a.source_key = s.source_key
        ORDER BY a.run_ts DESC
        LIMIT %s;
        """,
        (limit,),
    )
