from __future__ import annotations

from app.repositories.base import fetch_all, fetch_one


def get_country_snapshot(country_code: str) -> list[dict]:
    return fetch_all(
        """
        SELECT
            country_name,
            canonical_name,
            source_name,
            year,
            value,
            unit,
            is_estimate
        FROM marts.mart_latest_by_country
        WHERE iso3 = %s
        ORDER BY canonical_name, source_name;
        """,
        (country_code,),
    )


def get_indicator_history(country_code: str, indicator_code: str, limit: int = 6) -> list[dict]:
    return fetch_all(
        """
        SELECT
            country_name,
            canonical_code,
            canonical_name,
            source_name,
            year,
            value,
            unit,
            is_estimate
        FROM marts.mart_annual_snapshot
        WHERE iso3 = %s
          AND canonical_code = %s
          AND value IS NOT NULL
        ORDER BY year DESC, source_name
        LIMIT %s;
        """,
        (country_code, indicator_code, limit),
    )


def get_country_discrepancies(country_code: str, limit: int = 5) -> list[dict]:
    return fetch_all(
        """
        SELECT
            country_name,
            canonical_code,
            canonical_name,
            year,
            world_bank_value,
            imf_value,
            absolute_difference,
            unit
        FROM marts.mart_source_discrepancy
        WHERE iso3 = %s
        ORDER BY absolute_difference DESC
        LIMIT %s;
        """,
        (country_code, limit),
    )


def get_forecast_run_bundle(run_id: str) -> dict | None:
    run = fetch_one(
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
    if run is None:
        return None

    metrics = fetch_all(
        """
        SELECT model_name, mae, rmse, mape, smape
        FROM marts.mart_forecast_metrics
        WHERE run_id = %s::uuid
        ORDER BY rmse ASC, model_name;
        """,
        (run_id,),
    )
    predictions = fetch_all(
        """
        SELECT model_name, forecast_year, forecast_step, forecast_value, lower_bound, upper_bound
        FROM marts.mart_forecast_predictions
        WHERE run_id = %s::uuid
        ORDER BY forecast_step;
        """,
        (run_id,),
    )
    run["metrics"] = metrics
    run["predictions"] = predictions
    return run
