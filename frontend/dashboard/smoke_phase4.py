from __future__ import annotations

try:
    from frontend.dashboard.api_client import get_api_base_url
except ModuleNotFoundError:
    from api_client import get_api_base_url


def smoke() -> dict:
    return {
        "api_base_url": get_api_base_url(),
        "ok": True,
    }


if __name__ == "__main__":
    print(smoke())
