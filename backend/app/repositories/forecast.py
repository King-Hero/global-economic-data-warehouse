from __future__ import annotations

from app.repositories.base import fetch_all, fetch_one
from src.utils.db import get_cursor


def ensure_forecast_tables() -> None:
    with get_cursor() as cur:
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS marts.mart_forecast_runs (
                run_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                country_code TEXT NOT NULL,
                indicator_code TEXT NOT NULL,
                horizon_months INT NOT NULL,
                horizon_steps INT NOT NULL,
                selected_model TEXT NOT NULL,
                run_ts TIMESTAMP DEFAULT NOW()
            );
            """
        )
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS marts.mart_forecast_metrics (
                metric_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                run_id UUID NOT NULL REFERENCES marts.mart_forecast_runs (run_id) ON DELETE CASCADE,
                model_name TEXT NOT NULL,
                mae NUMERIC,
                rmse NUMERIC,
                mape NUMERIC,
                smape NUMERIC
            );
            """
        )
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS marts.mart_forecast_predictions (
                prediction_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                run_id UUID NOT NULL REFERENCES marts.mart_forecast_runs (run_id) ON DELETE CASCADE,
                model_name TEXT NOT NULL,
                forecast_year INT NOT NULL,
                forecast_step INT NOT NULL,
                forecast_value NUMERIC NOT NULL,
                lower_bound NUMERIC,
                upper_bound NUMERIC
            );
            """
        )


def get_training_rows(country_code: str, indicator_code: str) -> list[dict]:
    return fetch_all(
        """
        SELECT
            year,
            value,
            CASE source_name
                WHEN 'world_bank' THEN 1
                WHEN 'imf' THEN 2
                WHEN 'fred' THEN 3
                ELSE 99
            END AS source_priority
        FROM marts.mart_annual_snapshot
        WHERE iso3 = %s
          AND canonical_code = %s
          AND value IS NOT NULL
        ORDER BY year, source_priority;
        """,
        (country_code, indicator_code),
    )


def insert_forecast_run(
    country_code: str,
    indicator_code: str,
    horizon_months: int,
    horizon_steps: int,
    selected_model: str,
) -> str:
    with get_cursor() as cur:
        cur.execute(
            """
            INSERT INTO marts.mart_forecast_runs (
                country_code,
                indicator_code,
                horizon_months,
                horizon_steps,
                selected_model
            )
            VALUES (%s, %s, %s, %s, %s)
            RETURNING run_id::text;
            """,
            (country_code, indicator_code, horizon_months, horizon_steps, selected_model),
        )
        return cur.fetchone()[0]


def insert_forecast_metrics(run_id: str, metrics: list[dict]) -> None:
    with get_cursor() as cur:
        cur.executemany(
            """
            INSERT INTO marts.mart_forecast_metrics (
                run_id,
                model_name,
                mae,
                rmse,
                mape,
                smape
            )
            VALUES (%s, %s, %s, %s, %s, %s);
            """,
            [
                (
                    run_id,
                    row["model_name"],
                    row["mae"],
                    row["rmse"],
                    row["mape"],
                    row["smape"],
                )
                for row in metrics
            ],
        )


def insert_forecast_predictions(run_id: str, predictions: list[dict]) -> None:
    with get_cursor() as cur:
        cur.executemany(
            """
            INSERT INTO marts.mart_forecast_predictions (
                run_id,
                model_name,
                forecast_year,
                forecast_step,
                forecast_value,
                lower_bound,
                upper_bound
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s);
            """,
            [
                (
                    run_id,
                    row["model_name"],
                    row["forecast_year"],
                    row["forecast_step"],
                    row["forecast_value"],
                    row["lower_bound"],
                    row["upper_bound"],
                )
                for row in predictions
            ],
        )


def get_forecast_run(run_id: str) -> dict | None:
    return fetch_one(
        """
        SELECT
            run_id::text AS run_id,
            country_code,
            indicator_code,
            horizon_months,
            horizon_steps,
            selected_model
        FROM marts.mart_forecast_runs
        WHERE run_id = %s::uuid;
        """,
        (run_id,),
    )


def get_forecast_metrics(run_id: str) -> list[dict]:
    return fetch_all(
        """
        SELECT
            model_name,
            mae,
            rmse,
            mape,
            smape
        FROM marts.mart_forecast_metrics
        WHERE run_id = %s::uuid
        ORDER BY model_name;
        """,
        (run_id,),
    )


def get_forecast_predictions(run_id: str) -> list[dict]:
    return fetch_all(
        """
        SELECT
            model_name,
            forecast_year,
            forecast_step,
            forecast_value,
            lower_bound,
            upper_bound
        FROM marts.mart_forecast_predictions
        WHERE run_id = %s::uuid
        ORDER BY model_name, forecast_step;
        """,
        (run_id,),
    )
