from __future__ import annotations

import math

import numpy as np
import pandas as pd


def calculate_metrics(actual: pd.Series, predicted: pd.Series) -> dict[str, float | None]:
    actual_arr = actual.astype(float).to_numpy()
    pred_arr = predicted.astype(float).to_numpy()

    mae = float(np.mean(np.abs(actual_arr - pred_arr)))
    rmse = float(math.sqrt(np.mean((actual_arr - pred_arr) ** 2)))

    non_zero = actual_arr != 0
    if non_zero.any():
        mape = float(np.mean(np.abs((actual_arr[non_zero] - pred_arr[non_zero]) / actual_arr[non_zero])) * 100)
    else:
        mape = None

    denominator = (np.abs(actual_arr) + np.abs(pred_arr)) / 2
    valid = denominator != 0
    if valid.any():
        smape = float(np.mean(np.abs(actual_arr[valid] - pred_arr[valid]) / denominator[valid]) * 100)
    else:
        smape = None

    return {
        "mae": round(mae, 4),
        "rmse": round(rmse, 4),
        "mape": round(mape, 4) if mape is not None else None,
        "smape": round(smape, 4) if smape is not None else None,
    }
