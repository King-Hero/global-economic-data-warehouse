from __future__ import annotations

from fastapi import APIRouter, Query

from app.schemas.system import SystemHealthResponse
from app.services.system_service import get_system_health


router = APIRouter(prefix="/system", tags=["system"])


@router.get("/health", response_model=SystemHealthResponse)
def system_health(limit: int = Query(default=25, ge=1, le=100)) -> SystemHealthResponse:
    return SystemHealthResponse(**get_system_health(limit=limit))
