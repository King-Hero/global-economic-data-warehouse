from __future__ import annotations

from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_system_health_endpoint():
    response = client.get("/system/health")
    assert response.status_code == 200

    payload = response.json()
    assert "audit_records" in payload
    assert "sources_seen" in payload
    assert "recent_audits" in payload
    assert isinstance(payload["recent_audits"], list)


def test_product_api_paths_exist_in_openapi():
    response = client.get("/openapi.json")
    assert response.status_code == 200

    payload = response.json()
    paths = payload["paths"].keys()
    assert "/system/health" in paths
    assert "/forecast/run" in paths
    assert "/qa/ask" in paths
