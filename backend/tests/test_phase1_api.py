from __future__ import annotations

from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_health_endpoint():
    response = client.get("/health")
    assert response.status_code == 200

    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["database"] == "ok"
    assert "service" in payload
    assert "version" in payload


def test_countries_endpoint():
    response = client.get("/countries")
    assert response.status_code == 200

    payload = response.json()
    assert len(payload) >= 7
    assert {"code", "name"}.issubset(payload[0].keys())


def test_indicators_endpoint():
    response = client.get("/indicators")
    assert response.status_code == 200

    payload = response.json()
    assert len(payload) >= 10
    assert {"code", "name"}.issubset(payload[0].keys())


def test_country_profile_endpoint():
    response = client.get("/country/JAM/profile")
    assert response.status_code == 200

    payload = response.json()
    assert payload["country_code"] == "JAM"
    assert payload["country_name"]
    assert isinstance(payload["latest_snapshot"], list)
    assert len(payload["latest_snapshot"]) > 0


def test_country_profile_404_for_unknown_country():
    response = client.get("/country/ZZZ/profile")
    assert response.status_code == 404


def test_datamart_endpoint():
    response = client.get("/datamarts/mart_latest_by_country?limit=5")
    assert response.status_code == 200

    payload = response.json()
    assert payload["mart_name"] == "mart_latest_by_country"
    assert payload["row_count"] <= 5
    assert isinstance(payload["rows"], list)


def test_datamart_endpoint_rejects_unknown_mart():
    response = client.get("/datamarts/not_a_real_mart")
    assert response.status_code == 404
