from __future__ import annotations

from fastapi.testclient import TestClient

from app.main import app
from src.utils.db import get_cursor


client = TestClient(app)


def test_forecast_run_endpoint_persists_results():
    response = client.post(
        "/forecast/run",
        json={
            "country_code": "JAM",
            "indicator_code": "GDP_GROWTH_ANNUAL",
            "horizon_months": 36,
        },
    )
    assert response.status_code == 200

    payload = response.json()
    assert payload["country_code"] == "JAM"
    assert payload["indicator_code"] == "GDP_GROWTH_ANNUAL"
    assert payload["horizon_months"] == 36
    assert payload["horizon_steps"] == 3
    assert payload["selected_model"] in {"naive_last_value", "linear_trend"}
    assert len(payload["metrics"]) == 2
    assert len(payload["predictions"]) == 3

    run_id = payload["run_id"]

    with get_cursor() as cur:
        cur.execute(
            "SELECT COUNT(*) FROM marts.mart_forecast_runs WHERE run_id = %s::uuid;",
            (run_id,),
        )
        run_count = cur.fetchone()[0]

        cur.execute(
            "SELECT COUNT(*) FROM marts.mart_forecast_metrics WHERE run_id = %s::uuid;",
            (run_id,),
        )
        metric_count = cur.fetchone()[0]

        cur.execute(
            "SELECT COUNT(*) FROM marts.mart_forecast_predictions WHERE run_id = %s::uuid;",
            (run_id,),
        )
        prediction_count = cur.fetchone()[0]

    assert run_count == 1
    assert metric_count == 2
    assert prediction_count == 3


def test_forecast_results_endpoint_returns_saved_run():
    run_response = client.post(
        "/forecast/run",
        json={
            "country_code": "CAN",
            "indicator_code": "INFLATION_CPI_ANNUAL",
            "horizon_months": 48,
        },
    )
    assert run_response.status_code == 200
    run_id = run_response.json()["run_id"]

    response = client.get(f"/forecast/results/{run_id}")
    assert response.status_code == 200

    payload = response.json()
    assert payload["run_id"] == run_id
    assert payload["country_code"] == "CAN"
    assert payload["horizon_steps"] == 4
    assert len(payload["metrics"]) == 2
    assert len(payload["predictions"]) == 4


def test_forecast_rejects_horizon_above_60_months():
    response = client.post(
        "/forecast/run",
        json={
            "country_code": "JAM",
            "indicator_code": "GDP_GROWTH_ANNUAL",
            "horizon_months": 61,
        },
    )
    assert response.status_code == 422


def test_forecast_results_404_for_unknown_run():
    response = client.get("/forecast/results/00000000-0000-0000-0000-000000000000")
    assert response.status_code == 404
