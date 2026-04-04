from __future__ import annotations

import os

import requests


def get_ollama_base_url() -> str:
    return os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434").rstrip("/")


def get_ollama_model() -> str:
    return os.getenv("OLLAMA_MODEL", "qwen2.5:7b")


def get_ollama_timeout_seconds() -> float:
    raw = os.getenv("OLLAMA_TIMEOUT_SECONDS", "20")
    try:
        return max(1.0, float(raw))
    except ValueError:
        return 20.0


def get_ollama_num_predict() -> int:
    raw = os.getenv("OLLAMA_NUM_PREDICT", "220")
    try:
        return max(32, int(raw))
    except ValueError:
        return 220


def get_qa_mode() -> str:
    return os.getenv("GEIS_QA_MODE", "auto").strip().lower()


def ollama_is_enabled() -> bool:
    return get_qa_mode() in {"auto", "ollama"}


def generate_with_ollama(prompt: str) -> str:
    response = requests.post(
        f"{get_ollama_base_url()}/api/generate",
        json={
            "model": get_ollama_model(),
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": 0.2,
                "num_predict": get_ollama_num_predict(),
            },
        },
        timeout=get_ollama_timeout_seconds(),
    )
    response.raise_for_status()
    payload = response.json()
    return str(payload.get("response", "")).strip()
