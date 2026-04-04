from __future__ import annotations

from math import ceil

from fastapi import HTTPException

from app.forecasting.data_prep import prepare_series, split_train_test
from app.forecasting.evaluate import calculate_metrics
from app.forecasting.predict import build_prediction_rows, residual_std
from app.forecasting.registry import MODEL_REGISTRY
from app.repositories import forecast as forecast_repository


def run_forecast(country_code: str, indicator_code: str, horizon_months: int) -> dict:
    normalized_country = country_code.upper()
    normalized_indicator = indicator_code.upper()

    if horizon_months > 60:
        raise HTTPException(status_code=400, detail="Forecast horizon cannot exceed 60 months.")

    forecast_repository.ensure_forecast_tables()

    rows = forecast_repository.get_training_rows(normalized_country, normalized_indicator)
    series_df = prepare_series(rows)
    if len(series_df) < 4:
        raise HTTPException(
            status_code=400,
            detail="Not enough historical annual data to run a forecast. Minimum 4 observations required.",
        )

    train_df, test_df = split_train_test(series_df, holdout_size=3)
    if test_df.empty:
        raise HTTPException(
            status_code=400,
            detail="Not enough data to evaluate baseline and trend models.",
        )

    metrics: list[dict] = []
    model_outputs: dict[str, dict] = {}

    for model_name, spec in MODEL_REGISTRY.items():
        model = spec["fit"](train_df)
        test_predictions = spec["predict"](model, test_df["year"].tolist())
        model_metrics = calculate_metrics(test_df["value"], test_predictions)
        metrics.append({"model_name": model_name, **model_metrics})
        model_outputs[model_name] = {
            "model": model,
            "test_predictions": test_predictions,
            "metrics": model_metrics,
        }

    selected_metric = min(metrics, key=lambda row: row["rmse"])
    selected_model_name = selected_metric["model_name"]
    selected_output = model_outputs[selected_model_name]

    horizon_steps = ceil(horizon_months / 12)
    last_year = int(series_df["year"].max())
    forecast_years = [last_year + step for step in range(1, horizon_steps + 1)]
    future_predictions = MODEL_REGISTRY[selected_model_name]["predict"](selected_output["model"], forecast_years)
    sigma = residual_std(test_df["value"], selected_output["test_predictions"])
    prediction_rows = build_prediction_rows(selected_model_name, future_predictions, sigma, horizon_steps)

    run_id = forecast_repository.insert_forecast_run(
        country_code=normalized_country,
        indicator_code=normalized_indicator,
        horizon_months=horizon_months,
        horizon_steps=horizon_steps,
        selected_model=selected_model_name,
    )
    forecast_repository.insert_forecast_metrics(run_id, metrics)
    forecast_repository.insert_forecast_predictions(run_id, prediction_rows)

    return {
        "run_id": run_id,
        "country_code": normalized_country,
        "indicator_code": normalized_indicator,
        "horizon_months": horizon_months,
        "horizon_steps": horizon_steps,
        "selected_model": selected_model_name,
        "metrics": metrics,
        "predictions": prediction_rows,
    }


def get_forecast_results(run_id: str) -> dict:
    forecast_repository.ensure_forecast_tables()

    run = forecast_repository.get_forecast_run(run_id)
    if run is None:
        raise HTTPException(status_code=404, detail=f"Forecast run not found: {run_id}")

    run["metrics"] = forecast_repository.get_forecast_metrics(run_id)
    run["predictions"] = forecast_repository.get_forecast_predictions(run_id)
    return run
