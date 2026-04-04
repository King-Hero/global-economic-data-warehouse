from __future__ import annotations

from fastapi import APIRouter, Query

from app.schemas.common import DatamartResponse
from app.services.datamart_service import get_datamart


router = APIRouter(prefix="/datamarts", tags=["datamarts"])


@router.get("/{mart_name}", response_model=DatamartResponse)
def datamart(mart_name: str, limit: int = Query(default=100, ge=1, le=5000)) -> DatamartResponse:
    return DatamartResponse(**get_datamart(mart_name, limit=limit))
