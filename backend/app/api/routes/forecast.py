from __future__ import annotations

from fastapi import APIRouter

from app.schemas.forecast import ForecastRunRequest, ForecastRunResponse
from app.services.forecast_service import get_forecast_results, run_forecast


router = APIRouter(prefix="/forecast", tags=["forecast"])


@router.post("/run", response_model=ForecastRunResponse)
def forecast_run(payload: ForecastRunRequest) -> ForecastRunResponse:
    return ForecastRunResponse(
        **run_forecast(
            country_code=payload.country_code,
            indicator_code=payload.indicator_code,
            horizon_months=payload.horizon_months,
        )
    )


@router.get("/results/{run_id}", response_model=ForecastRunResponse)
def forecast_results(run_id: str) -> ForecastRunResponse:
    return ForecastRunResponse(**get_forecast_results(run_id))
