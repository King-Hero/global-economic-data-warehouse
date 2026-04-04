from __future__ import annotations

import math

import pandas as pd


def predict_with_naive(model: dict, years: list[int]) -> pd.Series:
    return pd.Series([float(model["last_value"])] * len(years), index=years, dtype=float)


def predict_with_trend(model: dict, years: list[int]) -> pd.Series:
    slope = float(model["slope"])
    intercept = float(model["intercept"])
    return pd.Series([slope * year + intercept for year in years], index=years, dtype=float)


def build_prediction_rows(
    model_name: str,
    predictions: pd.Series,
    residual_std: float,
    horizon_steps: int,
) -> list[dict]:
    interval = residual_std * 1.96 if residual_std > 0 else None
    rows: list[dict] = []
    for idx, (year, value) in enumerate(predictions.items(), start=1):
        rows.append(
            {
                "model_name": model_name,
                "forecast_year": int(year),
                "forecast_step": idx if idx <= horizon_steps else idx,
                "forecast_value": round(float(value), 4),
                "lower_bound": round(float(value - interval), 4) if interval is not None else None,
                "upper_bound": round(float(value + interval), 4) if interval is not None else None,
            }
        )
    return rows


def residual_std(actual: pd.Series, predicted: pd.Series) -> float:
    if len(actual) == 0:
        return 0.0
    residuals = actual.astype(float) - predicted.astype(float)
    if len(residuals) == 1:
        return float(abs(residuals.iloc[0]))
    return float(math.sqrt((residuals.pow(2).mean())))
