from __future__ import annotations

import os
from pathlib import Path

import requests
from dotenv import load_dotenv


APP_FILE = Path(__file__).resolve()
FRONTEND_ROOT = APP_FILE.parents[1]
REPO_ROOT = APP_FILE.parents[2]
BACKEND_ROOT = REPO_ROOT / "backend"

for env_path in (REPO_ROOT / ".env", BACKEND_ROOT / ".env", FRONTEND_ROOT / ".env"):
    if env_path.exists():
        load_dotenv(env_path, override=False)


def get_api_base_url() -> str:
    raw = os.getenv("GEIS_API_BASE_URL", "http://127.0.0.1:8000")
    return raw.rstrip("/")


def get_api_timeout_seconds(default: float = 60.0, env_var: str = "GEIS_API_TIMEOUT_SECONDS") -> float:
    raw = os.getenv(env_var, str(default))
    try:
        return max(1.0, float(raw))
    except ValueError:
        return default


def api_get(path: str, params: dict | None = None) -> dict | list:
    response = requests.get(
        f"{get_api_base_url()}{path}",
        params=params,
        timeout=get_api_timeout_seconds(default=30.0, env_var="GEIS_API_GET_TIMEOUT_SECONDS"),
    )
    response.raise_for_status()
    return response.json()


def api_post(path: str, payload: dict, timeout: float | None = None) -> dict:
    response = requests.post(
        f"{get_api_base_url()}{path}",
        json=payload,
        timeout=timeout or get_api_timeout_seconds(default=60.0, env_var="GEIS_API_POST_TIMEOUT_SECONDS"),
    )
    response.raise_for_status()
    return response.json()
