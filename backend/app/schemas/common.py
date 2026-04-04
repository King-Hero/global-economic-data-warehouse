from __future__ import annotations

from pydantic import BaseModel


class HealthResponse(BaseModel):
    status: str
    database: str
    service: str
    version: str


class ListItem(BaseModel):
    code: str
    name: str


class DatamartResponse(BaseModel):
    mart_name: str
    row_count: int
    rows: list[dict]


class CountryProfileResponse(BaseModel):
    country_code: str
    country_name: str
    region: str | None = None
    income_group: str | None = None
    latest_snapshot: list[dict]
