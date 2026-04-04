from __future__ import annotations

from fastapi import FastAPI

from app.api.routes import datamarts, forecast, health, metadata, qa, system
from app.core.config import settings


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="API layer for the Global Economic Intelligence System.",
)

app.include_router(health.router)
app.include_router(metadata.router)
app.include_router(datamarts.router)
app.include_router(forecast.router)
app.include_router(qa.router)
app.include_router(system.router)
