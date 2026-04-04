from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    app_name: str = "Global Economic Intelligence Platform API"
    app_version: str = "0.1.0"
    supported_datamarts: tuple[str, ...] = (
        "mart_latest_by_country",
        "mart_annual_snapshot",
        "mart_fred_monthly",
        "mart_source_discrepancy",
    )


settings = Settings()
