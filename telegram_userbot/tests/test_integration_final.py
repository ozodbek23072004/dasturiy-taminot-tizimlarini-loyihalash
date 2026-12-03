"""Kompleks integratsiya testlari — butun tizim boshdan-oxir.

Alohida sinf emas, butun yo'l tekshiriladi: HTTP so'rov → autentifikatsiya
→ use case'lar → SQLite tarix → hodisalar → metrika. Tarmoqqa chiqilmaydi
(AI demo, yuboruvchi soxta). Bu fayl `integration` deb belgilangan.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.api.app import create_app
from app.config import Settings

pytestmark = pytest.mark.integration

KEYS = (("admin-1", "admin"), ("operator-2", "operator"), ("viewer-3", "viewer"))


@pytest.fixture
def client(tmp_path, monkeypatch) -> TestClient:
    """SQLite vaqtinchalik jildda, API kalitlari yoqilgan ilova."""
    monkeypatch.setattr("app.factories.DB_FILE", tmp_path / "userbot.db")
    monkeypatch.setattr("app.factories.STATE_FILE", tmp_path / "state.json")
    settings = Settings(
        ai_provider="demo",
        history_backend="sqlite",
        max_rpm=100,
        max_rph=1000,
        deliver_gap_min=0.0,
        deliver_gap_max=0.0,
        reply_to_chance=0.0,
        debounce=0.0,
        api_keys=KEYS,
    )
    return TestClient(create_app(settings))


def auth(key: str) -> dict:
    """`X-API-Key` sarlavhasini yasaydi."""
    return {"X-API-Key": key}


def test_full_http_flow_persists_history(client):
    """POST → AI javobi → tarix SQLite bazasiga yoziladi."""
    created = client.post(
        "/chats/11/messages",
        json={"text": "Bugun darslar qanday o'tdi?"},
        headers=auth("operator-2"),
    )

    assert created.status_code == 201
    assert created.json()["sent"] is True

    history = client.get("/chats/11/messages", headers=auth("viewer-3")).json()
    assert [item["role"] for item in history["messages"]] == ["user", "assistant"]


def test_metrics_and_events_after_request(client):
    """So'rovdan keyin metrika hisoblagichi va hodisa ko'rinadi."""
    client.post(
        "/chats/11/messages",
        json={"text": "Salom, nima gap?"},
        headers=auth("operator-2"),
    )

    body = client.get("/metrics").text

    assert 'userbot_http_requests_total{method="POST",status="201"} 1' in body
    assert 'userbot_events_total{event="ReplyDelivered"}' in body
    assert "userbot_uptime_seconds" in body


def test_auth_roles_across_the_flow(client):
    """401, 403 va 2xx holatlari butun oqim davomida ishlaydi."""
    assert client.get("/chats").status_code == 401
    assert client.delete("/chats/11", headers=auth("viewer-3")).status_code == 403
    assert client.get("/chats", headers=auth("viewer-3")).status_code == 200
    assert client.get("/health").status_code == 200
    assert client.get("/metrics").status_code == 200
