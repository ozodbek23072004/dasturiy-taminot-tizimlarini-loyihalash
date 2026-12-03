"""Autentifikatsiya va vakolatlar uchun testlar.

REST API kalit bilan himoyalanadi. Bu testlar uch holatni tekshiradi:
kalitsiz (401), roli yetmagan (403) va ruxsat berilgan (2xx) so'rovlar.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.api.app import create_app
from app.api.auth import Role, resolve_role
from app.config import Settings

KEYS = (
    ("admin-kalit", "admin"),
    ("operator-kalit", "operator"),
    ("viewer-kalit", "viewer"),
)


def make_settings(**overrides) -> Settings:
    """Test uchun demo sozlamalar (kalitlar bilan)."""
    base = dict(
        ai_provider="demo",
        history_backend="memory",
        max_rpm=100,
        max_rph=1000,
        deliver_gap_min=0.0,
        deliver_gap_max=0.0,
        reply_to_chance=0.0,
        api_keys=KEYS,
    )
    base.update(overrides)
    return Settings(**base)


@pytest.fixture
def client() -> TestClient:
    """Kalitlar yoqilgan ilova."""
    return TestClient(create_app(make_settings()))


@pytest.fixture
def open_client() -> TestClient:
    """Kalitlar sozlanmagan (himoya o'chiq) ilova."""
    return TestClient(create_app(make_settings(api_keys=())))


def auth(key: str) -> dict:
    """`X-API-Key` sarlavhasini yasaydi."""
    return {"X-API-Key": key}


# ── rol mantiqiy ─────────────────────────────────────────────────────────────
def test_role_levels_are_ordered():
    assert Role.viewer.level < Role.operator.level < Role.admin.level


def test_resolve_role_finds_matching_key():
    assert resolve_role(KEYS, "operator-kalit") is Role.operator
    assert resolve_role(KEYS, "yo'q-kalit") is None
    assert resolve_role(KEYS, None) is None


# ── 401: kalit yo'q yoki notanish ────────────────────────────────────────────
def test_request_without_key_is_rejected(client):
    assert client.get("/chats").status_code == 401


def test_request_with_unknown_key_is_rejected(client):
    assert client.get("/chats", headers=auth("begona")).status_code == 401


# ── 403: rol yetmaydi ────────────────────────────────────────────────────────
def test_viewer_cannot_send_messages(client):
    response = client.post(
        "/chats/11/messages", json={"text": "Salom"}, headers=auth("viewer-kalit")
    )
    assert response.status_code == 403


def test_operator_cannot_clear_history(client):
    assert client.delete("/chats/11", headers=auth("operator-kalit")).status_code == 403


# ── 2xx: ruxsat berilgan ─────────────────────────────────────────────────────
def test_viewer_can_read_chats(client):
    assert client.get("/chats", headers=auth("viewer-kalit")).status_code == 200


def test_operator_can_send_message(client):
    response = client.post(
        "/chats/11/messages",
        json={"text": "Salom, nima gap?"},
        headers=auth("operator-kalit"),
    )

    assert response.status_code == 201
    assert response.json()["sent"] is True


def test_admin_can_clear_history(client):
    client.post(
        "/chats/11/messages", json={"text": "Salom"}, headers=auth("admin-kalit")
    )

    assert client.delete("/chats/11", headers=auth("admin-kalit")).status_code == 204
    assert client.get("/chats/11/messages", headers=auth("admin-kalit")).status_code == 404


# ── /whoami va ochiq marshrutlar ─────────────────────────────────────────────
def test_whoami_reports_role(client):
    body = client.get("/whoami", headers=auth("viewer-kalit")).json()

    assert body == {"role": "viewer", "auth_enabled": True}


def test_health_is_public(client):
    assert client.get("/health").status_code == 200


def test_auth_disabled_when_no_keys(open_client):
    assert open_client.get("/chats").status_code == 200
    assert open_client.get("/whoami").json()["auth_enabled"] is False
