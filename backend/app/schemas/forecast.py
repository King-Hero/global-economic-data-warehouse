from __future__ import annotations

from pydantic import BaseModel, Field


class ForecastRunRequest(BaseModel):
    country_code: str = Field(min_length=3, max_length=3)
    indicator_code: str = Field(min_length=1)
    horizon_months: int = Field(default=36, ge=1, le=60)


class ForecastMetric(BaseModel):
    model_name: str
    mae: float
    rmse: float
    mape: float | None = None
    smape: float | None = None


class ForecastPrediction(BaseModel):
    model_name: str
    forecast_year: int
    forecast_step: int
    forecast_value: float
    lower_bound: float | None = None
    upper_bound: float | None = None


class ForecastRunResponse(BaseModel):
    run_id: str
    country_code: str
    indicator_code: str
    horizon_months: int
    horizon_steps: int
    selected_model: str
    metrics: list[ForecastMetric]
    predictions: list[ForecastPrediction]

