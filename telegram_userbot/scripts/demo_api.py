"""REST API bilan ishlash demosi.

Server avval ishga tushgan bo'lishi kerak:

    AI_PROVIDER=demo python -m app.api --port 8765 &

keyin:

    API_BASE=http://127.0.0.1:8765 python scripts/demo_api.py health
    API_BASE=http://127.0.0.1:8765 python scripts/demo_api.py message
    API_BASE=http://127.0.0.1:8765 python scripts/demo_api.py chats
    API_BASE=http://127.0.0.1:8765 python scripts/demo_api.py paths
"""

from __future__ import annotations

import argparse
import json
import os

import httpx

BASE = os.getenv("API_BASE", "http://127.0.0.1:8000")
CHAT_ID = 11


def show(response: httpx.Response) -> None:
    print(f"{response.request.method} {response.request.url} → {response.status_code}")
    try:
        print(json.dumps(response.json(), ensure_ascii=False, indent=2))
    except ValueError:
        print(response.text)


def health() -> None:
    show(httpx.get(f"{BASE}/health"))


def message() -> None:
    show(
        httpx.post(
            f"{BASE}/chats/{CHAT_ID}/messages",
            json={"text": "Bugun darslar qanday otdi?"},
        )
    )


def chats() -> None:
    show(httpx.get(f"{BASE}/chats"))
    show(httpx.get(f"{BASE}/chats/{CHAT_ID}/messages"))


def paths() -> None:
    """OpenAPI sxemasidan yo'llar jadvalini chiqaradi."""
    schema = httpx.get(f"{BASE}/openapi.json").json()

    print(f"OPENAPI {BASE}/openapi.json")
    print(f"  {schema['info']['title']}  v{schema['info']['version']}")
    print("=" * 76)
    for path, methods in schema["paths"].items():
        for method, spec in methods.items():
            print(f"  {method.upper():<7}{path:<30}{spec['summary']}")
    print("=" * 76)
    names = [n for n in schema["components"]["schemas"] if "Validation" not in n]
    print("  Sxemalar:", ", ".join(names))


def main() -> None:
    parser = argparse.ArgumentParser(description="Userbot REST API demosi")
    parser.add_argument(
        "action", choices=["health", "message", "chats", "paths"]
    )
    args = parser.parse_args()

    actions = {
        "health": health,
        "message": message,
        "chats": chats,
        "paths": paths,
    }
    actions[args.action]()


if __name__ == "__main__":
    main()
