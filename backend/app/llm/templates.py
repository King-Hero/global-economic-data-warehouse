from __future__ import annotations


def unsupported_response() -> dict:
    return {
        "answer_text": (
            "I can only answer supported, retrieval-grounded questions about country summaries, "
            "indicator history, source discrepancies, and stored forecast runs."
        ),
        "question_type": "unsupported",
        "answer_mode": "unsupported",
        "data_sources_used": [],
        "confidence_note": "Refused because the request is outside the current safe scope.",
    }


def build_template_answer(question_type: str, evidence, data_sources: list[str]) -> dict:
    if question_type == "country_summary":
        if not evidence:
            return unsupported_response()
        country_name = evidence[0]["country_name"]
        highlights = []
        for row in evidence[:3]:
            highlights.append(f"{row['canonical_name']} is {row['value']} {row['unit']} from {row['source_name']} ({row['year']})")
        return {
            "answer_text": f"{country_name} latest macro snapshot: " + "; ".join(highlights) + ".",
            "question_type": question_type,
            "answer_mode": "template",
            "data_sources_used": data_sources,
            "confidence_note": "Grounded in mart_latest_by_country only.",
        }

    if question_type == "indicator_trend":
        if not evidence:
            return unsupported_response()
        latest = evidence[0]
        oldest = evidence[-1]
        return {
            "answer_text": (
                f"For {latest['country_name']}, {latest['canonical_name']} moved from "
                f"{oldest['value']} in {oldest['year']} to {latest['value']} in {latest['year']} "
                f"based on the retrieved annual snapshot rows."
            ),
            "question_type": question_type,
            "answer_mode": "template",
            "data_sources_used": data_sources,
            "confidence_note": "Grounded in mart_annual_snapshot history only.",
        }

    if question_type == "country_discrepancy":
        if not evidence:
            return unsupported_response()
        top_gap = evidence[0]
        return {
            "answer_text": (
                f"The largest retrieved source discrepancy for {top_gap['country_name']} is "
                f"{top_gap['canonical_name']} in {top_gap['year']}, where the absolute difference is "
                f"{top_gap['absolute_difference']} {top_gap['unit']}."
            ),
            "question_type": question_type,
            "answer_mode": "template",
            "data_sources_used": data_sources,
            "confidence_note": "Grounded in mart_source_discrepancy only.",
        }

    if question_type == "forecast_explanation":
        if not evidence:
            return {
                "answer_text": "I could not find that forecast run in the stored forecast tables.",
                "question_type": question_type,
                "answer_mode": "template",
                "data_sources_used": data_sources,
                "confidence_note": "No stored forecast evidence was found for the supplied run_id.",
            }
        best_metric = evidence["metrics"][0] if evidence["metrics"] else None
        first_prediction = evidence["predictions"][0] if evidence["predictions"] else None
        prediction_text = ""
        if first_prediction is not None:
            prediction_text = (
                f" The first forecast step is {first_prediction['forecast_year']} with value "
                f"{first_prediction['forecast_value']}."
            )
        metric_text = ""
        if best_metric is not None:
            metric_text = (
                f" The stored best-evaluated model appears to be {evidence['selected_model']} "
                f"with RMSE {best_metric['rmse']} and MAE {best_metric['mae']}."
            )
        return {
            "answer_text": (
                f"Forecast run {evidence['run_id']} covers {evidence['country_code']} "
                f"and {evidence['indicator_code']} over {evidence['horizon_months']} months."
                + metric_text
                + prediction_text
            ),
            "question_type": question_type,
            "answer_mode": "template",
            "data_sources_used": data_sources,
            "confidence_note": "Grounded in stored forecast runs, metrics, and predictions only.",
        }

    return unsupported_response()
