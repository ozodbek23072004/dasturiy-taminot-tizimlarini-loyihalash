"""Hodisalar shinasi va use case integratsiyasi uchun testlar.

Bu yerda ham tarmoq yo'q: shina xotirada ishlaydi, use case'larga esa
portlarning soxta bajarilishlari beriladi.
"""

import pytest

from app.config import Settings
from app.container import Container
from app.domain.events import (
    Event,
    MessageReceived,
    ReplyDelivered,
    ReplyGenerated,
    ReplySkipped,
)
from app.domain.messages import ChatMessage
from app.domain.rate_limit import RateLimiter
from app.domain.reply import ReplyPlan
from app.events import AsyncEventBus, CollectListener, StatsListener
from app.usecases.deliver_reply import DeliverReply
from app.usecases.generate_reply import GenerateReply


class FakeAI:
    """AIProvider portining soxta bajarilishi."""

    def __init__(self, answer: str = "Salom, qalaysan?") -> None:
        self.answer = answer

    async def complete(self, messages: list[dict]) -> str:
        return self.answer


class FakeHistory:
    """HistoryStore portining soxta bajarilishi."""

    def __init__(self) -> None:
        self.saved: list[tuple[int, str, str]] = []

    def get(self, user_id: int) -> list[dict]:
        return []

    def append(self, user_id: int, user_text: str, assistant_text: str) -> None:
        self.saved.append((user_id, user_text, assistant_text))

    def clear(self, chat_id: int) -> None:
        pass

    def cleanup(self, ttl_seconds: int) -> int:
        return 0


class FakeSender:
    """MessageSender portining soxta bajarilishi."""

    def __init__(self, ok: bool = True) -> None:
        self.ok = ok
        self.sent: list[str] = []

    async def typing(self, chat_id: int, seconds: float) -> None:
        pass

    async def send(self, chat_id: int, text: str, reply_to: int | None = None) -> bool:
        if self.ok:
            self.sent.append(text)
        return self.ok

    async def mark_read(self, chat_id: int) -> None:
        pass


def message(text: str = "Salom") -> ChatMessage:
    """Test uchun oddiy kiruvchi xabar."""
    return ChatMessage(chat_id=7, sender_id=7, text=text)


# ── shina ────────────────────────────────────────────────────────────────────
@pytest.mark.asyncio
async def test_subscriber_receives_event():
    bus = AsyncEventBus()
    collector = CollectListener()
    bus.subscribe(MessageReceived, collector)

    await bus.publish(MessageReceived(chat_id=7, sender_id=7, text_length=5))

    assert collector.names == ["MessageReceived"]
    assert collector.events[0].chat_id == 7


@pytest.mark.asyncio
async def test_subscribers_run_in_registration_order():
    bus = AsyncEventBus()
    order: list[str] = []

    bus.subscribe(MessageReceived, lambda event: order.append("birinchi"))
    bus.subscribe(MessageReceived, lambda event: order.append("ikkinchi"))

    await bus.publish(MessageReceived(chat_id=7, sender_id=7, text_length=5))

    assert order == ["birinchi", "ikkinchi"]


@pytest.mark.asyncio
async def test_event_types_are_isolated():
    bus = AsyncEventBus()
    collector = CollectListener()
    bus.subscribe(ReplyDelivered, collector)

    await bus.publish(MessageReceived(chat_id=7, sender_id=7, text_length=5))

    assert collector.events == []


@pytest.mark.asyncio
async def test_base_event_subscriber_gets_everything():
    bus = AsyncEventBus()
    collector = CollectListener()
    bus.subscribe(Event, collector)

    await bus.publish(MessageReceived(chat_id=7, sender_id=7, text_length=5))
    await bus.publish(ReplyDelivered(chat_id=7, parts=1, chars=10))

    assert collector.names == ["MessageReceived", "ReplyDelivered"]


@pytest.mark.asyncio
async def test_failing_handler_does_not_stop_others():
    bus = AsyncEventBus()
    collector = CollectListener()

    def boom(event):
        raise RuntimeError("buzildi")

    bus.subscribe(ReplyDelivered, boom)
    bus.subscribe(ReplyDelivered, collector)

    delivered = await bus.publish(ReplyDelivered(chat_id=7, parts=1, chars=10))

    assert delivered == 1                   # faqat muvaffaqiyatli ishlovchi
    assert bus.errors == 1
    assert collector.names == ["ReplyDelivered"]


@pytest.mark.asyncio
async def test_publish_returns_delivered_count():
    bus = AsyncEventBus()
    bus.subscribe(Event, lambda event: None)
    bus.subscribe(MessageReceived, lambda event: None)

    assert await bus.publish(MessageReceived(chat_id=7, sender_id=7, text_length=5)) == 2
    assert await bus.publish(ReplyDelivered(chat_id=7, parts=1, chars=10)) == 1


def test_subscribe_rejects_non_event_type():
    bus = AsyncEventBus()

    with pytest.raises(TypeError):
        bus.subscribe(dict, lambda event: None)


def test_stats_listener_counts():
    bus = AsyncEventBus()
    stats = StatsListener()
    bus.subscribe(Event, stats)

    stats(MessageReceived(chat_id=7, sender_id=7, text_length=5))
    stats(ReplyDelivered(chat_id=7, parts=1, chars=10))
    stats(ReplyDelivered(chat_id=7, parts=1, chars=10))

    assert stats.total == 3
    assert stats.snapshot() == {"MessageReceived": 1, "ReplyDelivered": 2}


# ── use case'lar hodisa e'lon qiladi ─────────────────────────────────────────
@pytest.mark.asyncio
async def test_generate_publishes_reply_generated():
    bus = AsyncEventBus()
    collector = CollectListener()
    bus.subscribe(ReplyGenerated, collector)

    generate = GenerateReply(
        ai=FakeAI("Salom, qalaysan?"),
        history=FakeHistory(),
        system_prompt="",
        bus=bus,
    )
    plan = await generate(message())

    assert plan.part_count == 1
    assert collector.names == ["ReplyGenerated"]
    assert collector.events[0].chars == plan.total_chars


@pytest.mark.asyncio
async def test_generate_publishes_skipped_on_empty_answer():
    bus = AsyncEventBus()
    collector = CollectListener()
    bus.subscribe(ReplySkipped, collector)

    generate = GenerateReply(
        ai=FakeAI("   "),
        history=FakeHistory(),
        system_prompt="",
        bus=bus,
    )
    plan = await generate(message())

    assert plan.is_empty
    assert collector.names == ["ReplySkipped"]
    assert collector.events[0].reason == "bo'sh javob"


@pytest.mark.asyncio
async def test_deliver_publishes_reply_delivered():
    bus = AsyncEventBus()
    collector = CollectListener()
    bus.subscribe(ReplyDelivered, collector)

    deliver = DeliverReply(
        sender=FakeSender(),
        history=FakeHistory(),
        limiter=RateLimiter(per_minute=6, per_hour=60),
        bus=bus,
    )
    plan = ReplyPlan(parts=["Salom"], typing_seconds=[0.1])

    assert await deliver(message(), plan) is True
    assert collector.names == ["ReplyDelivered"]
    assert collector.events[0].parts == 1


@pytest.mark.asyncio
async def test_deliver_publishes_skipped_on_limit():
    bus = AsyncEventBus()
    collector = CollectListener()
    bus.subscribe(ReplySkipped, collector)

    limiter = RateLimiter(per_minute=1, per_hour=1)
    limiter.record()                        # limitni oldindan to'ldiramiz

    deliver = DeliverReply(
        sender=FakeSender(),
        history=FakeHistory(),
        limiter=limiter,
        bus=bus,
    )

    assert await deliver(message(), ReplyPlan(parts=["Salom"])) is False
    assert collector.names == ["ReplySkipped"]
    assert collector.events[0].reason == "limit"


@pytest.mark.asyncio
async def test_use_case_works_without_bus():
    generate = GenerateReply(ai=FakeAI(), history=FakeHistory(), system_prompt="")

    plan = await generate(message())

    assert plan.part_count == 1


# ── konteyner ────────────────────────────────────────────────────────────────
@pytest.mark.asyncio
async def test_container_wires_event_bus():
    container = Container(settings=Settings(ai_provider="demo", history_backend="memory"))

    assert container.events.subscribers() == 2
    assert container.generate.bus is container.events
    assert container.deliver.bus is container.events

    await container.events.publish(
        MessageReceived(chat_id=7, sender_id=7, text_length=5)
    )

    assert container.event_stats.total == 1
    assert container.event_log.seen == ["MessageReceived"]
