from __future__ import annotations

from app.forecasting.predict import predict_with_naive, predict_with_trend
from app.forecasting.train import fit_naive_model, fit_trend_model


MODEL_REGISTRY = {
    "naive_last_value": {
        "fit": fit_naive_model,
        "predict": predict_with_naive,
    },
    "linear_trend": {
        "fit": fit_trend_model,
        "predict": predict_with_trend,
    },
}
