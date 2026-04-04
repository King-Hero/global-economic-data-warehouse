from __future__ import annotations

from app.llm.answer_service import answer_question


def ask_question(question: str) -> dict:
    return answer_question(question)


def explain_forecast(run_id: str) -> dict:
    return answer_question(f"Explain forecast run {run_id}")
