"""REST API uchun testlar — tarmoqsiz, TestClient orqali.

`TestClient` so'rovni to'g'ridan-to'g'ri ilovaga beradi: port ochilmaydi,
internet kerak emas. AI esa `demo` provayderi bilan almashtirilgan.
"""

import pytest
from fastapi.testclient import TestClient

from app.api.app import create_app
from app.config import Settings


@pytest.fixture
def client() -> TestClient:
    settings = Settings(
        ai_provider="demo",
        history_backend="memory",
        max_rpm=100,
        max_rph=1000,
        deliver_gap_min=0.0,
        deliver_gap_max=0.0,
        reply_to_chance=0.0,
    )
    return TestClient(create_app(settings))


def test_health_reports_configuration(client):
    body = client.get("/health").json()

    assert body["status"] == "ok"
    assert body["ai_provider"] == "demo"
    assert body["history_backend"] == "memory"
    assert body["split_strategy"] == "smart"


def test_post_message_returns_reply_parts(client):
    response = client.post(
        "/chats/11/messages",
        json={"text": "Bugun darslar qanday otdi?"},
    )

    assert response.status_code == 201
    body = response.json()
    assert body["sent"] is True
    assert body["parts"] == ["Darslar yaxshi o'tdi, keyin kutubxonaga bordim."]
    assert body["typing_seconds"]


def test_message_and_reply_are_saved_in_history(client):
    client.post("/chats/11/messages", json={"text": "Salom, nima gap?"})

    chats = client.get("/chats").json()
    assert chats == [{"chat_id": 11, "message_count": 2}]

    history = client.get("/chats/11/messages").json()
    assert [m["role"] for m in history["messages"]] == ["user", "assistant"]


def test_blank_message_is_rejected(client):
    response = client.post("/chats/11/messages", json={"text": "   "})
    assert response.status_code == 400
    assert "bo'sh" in response.json()["detail"]


def test_empty_body_is_rejected_by_schema(client):
    assert client.post("/chats/11/messages", json={"text": ""}).status_code == 422
    assert client.post("/chats/11/messages", json={}).status_code == 422


def test_unknown_chat_returns_404(client):
    assert client.get("/chats/99/messages").status_code == 404


def test_delete_clears_chat(client):
    client.post("/chats/11/messages", json={"text": "Salom"})
    assert client.delete("/chats/11").status_code == 204
    assert client.get("/chats").json() == []


def test_rate_limit_returns_429():
    settings = Settings(
        ai_provider="demo",
        max_rpm=1,
        max_rph=10,
        deliver_gap_min=0.0,
        deliver_gap_max=0.0,
        reply_to_chance=0.0,
    )
    client = TestClient(create_app(settings))

    assert client.post("/chats/11/messages", json={"text": "Salom"}).status_code == 201
    assert client.post("/chats/11/messages", json={"text": "Salom"}).status_code == 429


def test_openapi_documents_every_path(client):
    schema = client.get("/openapi.json").json()
    paths = schema["paths"]

    assert set(paths) == {
        "/health",
        "/metrics",
        "/whoami",
        "/chats",
        "/chats/{chat_id}/messages",
        "/chats/{chat_id}",
    }
    assert "post" in paths["/chats/{chat_id}/messages"]
    assert schema["info"]["title"].startswith("Telegram AI Userbot")


def test_docs_page_is_served(client):
    response = client.get("/docs")
    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
