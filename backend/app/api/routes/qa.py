from __future__ import annotations

from fastapi import APIRouter

from app.schemas.qa import QAAskRequest, QAExplainForecastRequest, QAResponse
from app.services.qa_service import ask_question, explain_forecast


router = APIRouter(prefix="/qa", tags=["qa"])


@router.post("/ask", response_model=QAResponse)
def qa_ask(payload: QAAskRequest) -> QAResponse:
    return QAResponse(**ask_question(payload.question))


@router.post("/explain-forecast", response_model=QAResponse)
def qa_explain_forecast(payload: QAExplainForecastRequest) -> QAResponse:
    return QAResponse(**explain_forecast(payload.run_id))
