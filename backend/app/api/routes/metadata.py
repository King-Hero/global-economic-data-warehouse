from __future__ import annotations

from fastapi import APIRouter

from app.schemas.common import CountryProfileResponse, ListItem
from app.services.metadata_service import get_country_profile, list_countries, list_indicators


router = APIRouter(tags=["metadata"])


@router.get("/countries", response_model=list[ListItem])
def countries() -> list[ListItem]:
    return [ListItem(**item) for item in list_countries()]


@router.get("/indicators", response_model=list[ListItem])
def indicators() -> list[ListItem]:
    return [ListItem(**item) for item in list_indicators()]


@router.get("/country/{country_code}/profile", response_model=CountryProfileResponse)
def country_profile(country_code: str) -> CountryProfileResponse:
    return CountryProfileResponse(**get_country_profile(country_code))
