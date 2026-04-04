from __future__ import annotations

import numpy as np
import pandas as pd


def fit_naive_model(train_df: pd.DataFrame) -> dict:
    last_value = float(train_df["value"].iloc[-1])
    return {"model_name": "naive_last_value", "last_value": last_value}


def fit_trend_model(train_df: pd.DataFrame) -> dict:
    x = train_df["year"].astype(float).to_numpy()
    y = train_df["value"].astype(float).to_numpy()

    if len(train_df) < 2 or np.allclose(y, y[0]):
        return {"model_name": "linear_trend", "slope": 0.0, "intercept": float(y[-1])}

    slope, intercept = np.polyfit(x, y, 1)
    return {
        "model_name": "linear_trend",
        "slope": float(slope),
        "intercept": float(intercept),
    }
