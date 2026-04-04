from __future__ import annotations

import re


COUNTRY_CODES = {"USA", "GBR", "JAM", "CAN", "DEU", "ARE", "SGP"}
INDICATOR_CODES = {
    "GDP_GROWTH_ANNUAL",
    "INFLATION_CPI_ANNUAL",
    "UNEMPLOYMENT_RATE",
    "GDP_PER_CAPITA_USD",
    "CURRENT_ACCOUNT_PCT_GDP",
    "GROSS_PUBLIC_DEBT_PCT_GDP",
}


def classify_question(question: str) -> dict:
    q = question.strip()
    upper = q.upper()

    if any(word in upper for word in ["PASSWORD", "SECRET", "TOKEN", "KEY", "CREDENTIAL"]):
        return {"question_type": "unsupported", "country_code": None, "indicator_code": None}

    run_id_match = re.search(r"\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b", q, re.I)
    if run_id_match and ("FORECAST" in upper or "EXPLAIN" in upper):
        return {
            "question_type": "forecast_explanation",
            "run_id": run_id_match.group(0),
            "country_code": None,
            "indicator_code": None,
        }

    country_code = next((code for code in COUNTRY_CODES if code in upper), None)
    indicator_code = next((code for code in INDICATOR_CODES if code in upper), None)

    if "DISCREPANC" in upper and country_code:
        return {"question_type": "country_discrepancy", "country_code": country_code, "indicator_code": None}
    if ("PROFILE" in upper or "SUMMARY" in upper or "COUNTRY" in upper) and country_code:
        return {"question_type": "country_summary", "country_code": country_code, "indicator_code": None}
    if ("TREND" in upper or "HISTORY" in upper or "INDICATOR" in upper) and country_code and indicator_code:
        return {"question_type": "indicator_trend", "country_code": country_code, "indicator_code": indicator_code}

    return {"question_type": "unsupported", "country_code": None, "indicator_code": None}
