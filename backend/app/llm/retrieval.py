from __future__ import annotations

from app.repositories import qa as qa_repository


def retrieve_for_question(classification: dict) -> dict:
    question_type = classification["question_type"]

    if question_type == "country_summary":
        country_code = classification["country_code"]
        return {
            "question_type": question_type,
            "evidence": qa_repository.get_country_snapshot(country_code),
            "data_sources_used": ["marts.mart_latest_by_country"],
        }

    if question_type == "indicator_trend":
        country_code = classification["country_code"]
        indicator_code = classification["indicator_code"]
        return {
            "question_type": question_type,
            "evidence": qa_repository.get_indicator_history(country_code, indicator_code),
            "data_sources_used": ["marts.mart_annual_snapshot"],
        }

    if question_type == "country_discrepancy":
        country_code = classification["country_code"]
        return {
            "question_type": question_type,
            "evidence": qa_repository.get_country_discrepancies(country_code),
            "data_sources_used": ["marts.mart_source_discrepancy"],
        }

    if question_type == "forecast_explanation":
        run_id = classification["run_id"]
        bundle = qa_repository.get_forecast_run_bundle(run_id)
        return {
            "question_type": question_type,
            "evidence": bundle,
            "data_sources_used": [
                "marts.mart_forecast_runs",
                "marts.mart_forecast_metrics",
                "marts.mart_forecast_predictions",
            ],
        }

    return {"question_type": "unsupported", "evidence": None, "data_sources_used": []}
