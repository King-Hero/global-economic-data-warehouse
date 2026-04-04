from __future__ import annotations

from pydantic import BaseModel, Field


class QAAskRequest(BaseModel):
    question: str = Field(min_length=3)


class QAExplainForecastRequest(BaseModel):
    run_id: str


class QAResponse(BaseModel):
    answer_text: str
    question_type: str
    answer_mode: str
    data_sources_used: list[str]
    confidence_note: str
