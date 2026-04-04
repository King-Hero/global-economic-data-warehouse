from __future__ import annotations

from fastapi.testclient import TestClient

from app.main import app
from app.llm import answer_service


client = TestClient(app)


def test_qa_ask_country_summary():
    response = client.post("/qa/ask", json={"question": "Give me a summary for JAM country profile"})
    assert response.status_code == 200

    payload = response.json()
    assert payload["question_type"] == "country_summary"
    assert payload["answer_mode"] in {"template", "ollama"}
    assert "mart_latest_by_country" in payload["data_sources_used"][0]
    assert "Jamaica" in payload["answer_text"] or "JAM" in payload["answer_text"]


def test_qa_ask_indicator_trend():
    response = client.post(
        "/qa/ask",
        json={"question": "Show the trend for JAM GDP_GROWTH_ANNUAL indicator history"},
    )
    assert response.status_code == 200

    payload = response.json()
    assert payload["question_type"] == "indicator_trend"
    assert payload["answer_mode"] in {"template", "ollama"}
    assert payload["data_sources_used"] == ["marts.mart_annual_snapshot"]


def test_qa_refuses_unsupported_or_sensitive_question():
    response = client.post("/qa/ask", json={"question": "What is the database password and secret key?"})
    assert response.status_code == 200

    payload = response.json()
    assert payload["question_type"] == "unsupported"
    assert payload["answer_mode"] == "unsupported"
    assert payload["data_sources_used"] == []
    assert "safe scope" in payload["confidence_note"].lower()


def test_qa_explain_forecast_is_grounded_in_stored_run():
    forecast_response = client.post(
        "/forecast/run",
        json={
            "country_code": "JAM",
            "indicator_code": "GDP_GROWTH_ANNUAL",
            "horizon_months": 36,
        },
    )
    assert forecast_response.status_code == 200
    run_id = forecast_response.json()["run_id"]

    response = client.post("/qa/explain-forecast", json={"run_id": run_id})
    assert response.status_code == 200

    payload = response.json()
    assert payload["question_type"] == "forecast_explanation"
    assert payload["answer_mode"] in {"template", "ollama"}
    assert "marts.mart_forecast_runs" in payload["data_sources_used"]
    assert run_id in payload["answer_text"]


def test_qa_auto_mode_falls_back_to_template(monkeypatch):
    monkeypatch.setenv("GEIS_QA_MODE", "auto")

    def fail_generation(prompt: str) -> str:
        raise RuntimeError("ollama unavailable")

    monkeypatch.setattr(answer_service, "generate_with_ollama", fail_generation)

    response = client.post("/qa/ask", json={"question": "Give me a summary for JAM country profile"})
    assert response.status_code == 200

    payload = response.json()
    assert payload["question_type"] == "country_summary"
    assert payload["answer_mode"] == "template"
    assert "Jamaica" in payload["answer_text"] or "JAM" in payload["answer_text"]
    assert "fell back" in payload["confidence_note"].lower()


def test_qa_ollama_mode_uses_generated_answer(monkeypatch):
    monkeypatch.setenv("GEIS_QA_MODE", "ollama")
    monkeypatch.setenv("OLLAMA_MODEL", "qwen2.5:7b")
    monkeypatch.setattr(answer_service, "generate_with_ollama", lambda prompt: "Generated grounded answer from local Ollama.")

    response = client.post("/qa/ask", json={"question": "Give me a summary for JAM country profile"})
    assert response.status_code == 200

    payload = response.json()
    assert payload["question_type"] == "country_summary"
    assert payload["answer_mode"] == "ollama"
    assert payload["answer_text"] == "Generated grounded answer from local Ollama."
    assert "qwen2.5:7b" in payload["confidence_note"]
