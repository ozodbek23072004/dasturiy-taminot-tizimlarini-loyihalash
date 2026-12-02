"""Integratsion testlar — qismlar birgalikda ishlaydimi.

Bu yerda bitta sinf emas, butun oqim tekshiriladi: xabar qabul qilinadi,
javob tayyorlanadi, yuboriladi va tarix haqiqiy SQLite bazasiga yoziladi.
Tarmoqqa chiqilmaydi — AI demo provayderi, yuboruvchi esa soxta.
"""

from __future__ import annotations

from dataclasses import replace

import pytest
from fastapi.testclient import TestClient

from app.api.app import create_app
from app.container import Container
from app.domain.events import Event
from app.domain.messages import ChatMessage
from app.events import CollectListener

# Bu fayldagi hamma testlar integratsion deb belgilanadi.
pytestmark = pytest.mark.integration


async def test_full_flow_delivers_and_saves_history(container, message, fake_sender):
    """Xabar → ShouldReply → GenerateReply → DeliverReply → SQLite."""
    assert container.should_reply(message, container.state) is True

    plan = await container.generate(message)
    assert plan.parts

    assert await container.deliver(message, plan) is True

    assert fake_sender.read == [message.chat_id]
    assert fake_sender.sent
    assert fake_sender.sent[0]["text"] == plan.parts[0]

    history = container.history.get(message.sender_id)
    assert [record["role"] for record in history] == ["user", "assistant"]
    assert history[0]["content"] == message.text


async def test_events_fire_in_order(container, message, fake_sender):
    """Javob yuborilganda hodisalar tartib bilan e'lon qilinadi."""
    collector = CollectListener()
    container.events.subscribe(Event, collector)

    plan = await container.generate(message)
    await container.deliver(message, plan)

    assert collector.names == ["ReplyGenerated", "ReplyDelivered"]


async def test_history_survives_new_container(fast_settings, message, fake_sender):
    """Yangi jarayon (yangi Container) eski tarixni bazadan o'qiydi."""
    first = Container(settings=fast_settings, sender=fake_sender)
    first.bind_user("Test")
    plan = await first.generate(message)
    await first.deliver(message, plan)
    first.history.close()

    second = Container(settings=fast_settings, sender=fake_sender)
    second.bind_user("Test")

    history = second.history.get(message.sender_id)
    assert len(history) == 2
    assert second.history.chats() == [message.sender_id]
    second.history.close()


async def test_disabled_state_persists_across_restart(fast_settings, fake_sender):
    """`.ai off` qayta ishga tushgandan keyin ham esda qoladi."""
    first = Container(settings=fast_settings, sender=fake_sender)
    first.state.set_enabled(False)
    first.save_state()
    first.history.close()

    second = Container(settings=fast_settings, sender=fake_sender)
    probe = ChatMessage(chat_id=5, sender_id=5, text="Salom")

    assert second.state.ai_enabled is False
    assert second.should_reply(probe, second.state) is False
    second.history.close()


async def test_limit_blocks_second_reply(fast_settings, message, fake_sender):
    """Daqiqa limiti tugagach javob yuborilmaydi va sabab e'lon qilinadi."""
    limited = replace(fast_settings, max_rpm=1, max_rph=1)
    built = Container(settings=limited, sender=fake_sender)
    built.bind_user("Test")
    collector = CollectListener()
    built.events.subscribe(Event, collector)

    plan = await built.generate(message)
    assert await built.deliver(message, plan) is True

    second = await built.generate(message)
    assert await built.deliver(message, second) is False

    assert len(fake_sender.sent) == 1
    assert "ReplySkipped" in collector.names
    assert collector.events[-1].reason == "limit"
    built.history.close()


async def test_api_and_container_share_the_same_history(fast_settings):
    """REST API orqali kelgan xabar boshqa Container'dan ham ko'rinadi."""
    client = TestClient(create_app(fast_settings))
    response = client.post("/chats/11/messages", json={"text": "Qanday rejalar bor?"})
    assert response.status_code == 201

    reader = Container(settings=fast_settings)
    assert reader.history.chats() == [11]
    assert [record["role"] for record in reader.history.get(11)] == [
        "user",
        "assistant",
    ]
    reader.history.close()