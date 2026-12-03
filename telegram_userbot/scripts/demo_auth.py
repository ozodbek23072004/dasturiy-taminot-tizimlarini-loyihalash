"""Kalit va rollar demosi — serverni talab qilmaydi.

Ilova xotirada yasaladi, so'rovlar `TestClient` orqali yuboriladi. Har bir
so'rov turli kalitlar bilan takrorlanib, natija jadval ko'rinishida
chiqariladi — qaysi rol qaysi amalga ruxsat olishi ko'rinadi.

    python scripts/demo_auth.py
"""

from __future__ import annotations

import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE))

from app.config import Settings, log

# Demo jadvali toza ko'rinishi uchun loglarni import oldidan o'chiramiz.
log.setLevel("ERROR")

from fastapi.testclient import TestClient  # noqa: E402

from app.api.app import create_app  # noqa: E402

KEYS = (
    ("admin-3f9a", "admin"),
    ("operator-7c21", "operator"),
    ("viewer-b45e", "viewer"),
)

# (metod, yo'l, kalit, izoh)
REQUESTS: list[tuple[str, str, str, str]] = [
    ("GET", "/health", "", "ochiq"),
    ("GET", "/chats", "", "kalitsiz"),
    ("GET", "/chats", "viewer-b45e", "viewer"),
    ("POST", "/chats/11/messages", "viewer-b45e", "viewer"),
    ("POST", "/chats/11/messages", "operator-7c21", "operator"),
    ("DELETE", "/chats/11", "operator-7c21", "operator"),
    ("DELETE", "/chats/11", "admin-3f9a", "admin"),
]

LINE = "=" * 66


def make_client() -> TestClient:
    """Demo sozlamalari bilan ilovani yasaydi."""
    settings = Settings(
        ai_provider="demo",
        history_backend="memory",
        max_rpm=100,
        max_rph=1000,
        deliver_gap_min=0.0,
        deliver_gap_max=0.0,
        reply_to_chance=0.0,
        api_keys=KEYS,
    )
    return TestClient(create_app(settings))


def call(client: TestClient, method: str, path: str, key: str) -> int:
    """So'rovni yuboradi va HTTP kodini qaytaradi."""
    headers = {"X-API-Key": key} if key else {}
    response = client.request(method, path, headers=headers, json={"text": "Salom"} if method == "POST" else None)
    return response.status_code


def main() -> None:
    """Har bir so'rovni ishga tushirib, natijani chiqaradi."""
    client = make_client()

    print(LINE)
    print("  Kalit va rollar demosi")
    print(LINE)
    print("  {:<7}{:<26}{:<16}{:<11}{}".format("Metod", "Yo'l", "Kalit", "Rol", "Kod"))
    print("-" * 66)

    for method, path, key, label in REQUESTS:
        code = call(client, method, path, key)
        shown = key or "—"
        print("  {:<7}{:<26}{:<16}{:<11}{}".format(method, path, shown, label, code))

    print(LINE)
    print("  401 — kalit yo'q yoki notanish")
    print("  403 — kalit bor, lekin roli yetmaydi")
    print("  2xx — ruxsat berilgan")
    print(LINE)


if __name__ == "__main__":
    main()
