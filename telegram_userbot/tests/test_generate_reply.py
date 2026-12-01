"""GenerateReply / DeliverReply uchun testlar — soxta adapterlar bilan.

Diqqat qiling: testlarda `openai` ham, `telethon` ham import qilinmaydi.
Use case'larga faqat port shartnomasini bajaruvchi oddiy sinflar beriladi.
Aynan shu — oltiyoqlama arxitekturaning amaliy foydasi.
"""

import pytest

from app.domain.messages import ChatMessage
from app.domain.splitting import SmartSplit
from app.domain.rate_limit import RateLimiter
from app.usecases.deliver_reply import DeliverReply
from app.usecases.generate_reply import GenerateReply


class FakeAI:
    """AIProvider portining soxta bajarilishi."""

    def __init__(self, answer: str) -> None:
        self.answer = answer
        self.calls: list[list[dict]] = []

    async def complete(self, messages: list[dict]) -> str:
        self.calls.append(messages)
        return self.answer


class FakeHistory:
    """HistoryStore portining soxta bajarilishi."""

    def __init__(self) -> None:
        self.items: dict[int, list[dict]] = {}
        self.saved: list[tuple[int, str, str]] = []

    def get(self, user_id: int) -> list[dict]:
        return list(self.items.get(user_id, ()))

    def append(self, user_id: int, user_text: str, assistant_text: str) -> None:
        self.saved.append((user_id, user_text, assistant_text))

    def clear(self, chat_id: int) -> None:
        self.items.pop(chat_id, None)

    def cleanup(self, ttl_seconds: int) -> int:
        return 0


class FakeSender:
    """MessageSender portining soxta bajarilishi."""

    def __init__(self) -> None:
        self.sent: list[tuple[int, str]] = []
        self.typing_calls: list[tuple[int, float]] = []
        self.read: list[int] = []

    async def typing(self, chat_id: int, seconds: float) -> None:
        self.typing_calls.append((chat_id, seconds))

    async def send(self, chat_id: int, text: str, reply_to: int | None = None) -> bool:
        self.sent.append((chat_id, text))
        return True

    async def mark_read(self, chat_id: int) -> None:
        self.read.append(chat_id)


def make_message(text="Salom, nima gap?") -> ChatMessage:
    return ChatMessage(chat_id=10, sender_id=20, text=text, message_id=5)


def make_generate(answer: str, history: FakeHistory | None = None) -> GenerateReply:
    return GenerateReply(
        ai=FakeAI(answer),
        history=history or FakeHistory(),
        system_prompt="Sen oddiy odamsan.",
        splitter=SmartSplit(soft_limit=60),
        cps_min=10.0,
        cps_max=10.0,
    )


@pytest.mark.asyncio
async def test_generate_reply_makes_short_plan():
    plan = await make_generate("Xo'p, mayli")(make_message())
    assert plan.parts == ["Xo'p, mayli"]
    assert plan.part_count == 1
    assert plan.total_chars == len("Xo'p, mayli")
    assert plan.typing_seconds[0] > 0


@pytest.mark.asyncio
async def test_generate_reply_sends_history_and_system_prompt():
    history = FakeHistory()
    history.items[20] = [{"role": "user", "content": "avvalgi gap"}]
    ai = FakeAI("ha")
    gen = GenerateReply(ai, history, system_prompt="SYS")

    await gen(make_message("yangi gap"))

    roles = [m["role"] for m in ai.calls[0]]
    assert roles == ["system", "user", "user"]
    assert ai.calls[0][0]["content"] == "SYS"
    assert ai.calls[0][-1]["content"] == "yangi gap"


@pytest.mark.asyncio
async def test_generate_reply_empty_answer_gives_empty_plan():
    plan = await make_generate("   ")(make_message())
    assert plan.is_empty is True
    assert plan.parts == []


@pytest.mark.asyncio
async def test_deliver_reply_sends_all_parts_and_saves_history():
    gen = make_generate(
        "Bugun universitetda darslar ertaroq tugadi. Keyin kutubxonaga bordim va "
        "kitob oldim. Kechqurun uyga qaytdim va dam oldim."
    )
    plan = await gen(make_message("uzun savol"))
    assert plan.part_count > 1

    sender, history = FakeSender(), FakeHistory()
    deliver = DeliverReply(
        sender=sender,
        history=history,
        limiter=RateLimiter(per_minute=10, per_hour=10),
        gap_min=0,
        gap_max=0,
        reply_to_chance=0,
    )
    assert await deliver(make_message("uzun savol"), plan) is True

    assert len(sender.sent) == plan.part_count
    assert [text for _, text in sender.sent] == plan.parts
    assert len(sender.typing_calls) == plan.part_count
    assert sender.read == [10]
    assert history.saved and history.saved[0][0] == 20


@pytest.mark.asyncio
async def test_deliver_reply_respects_rate_limit():
    gen = make_generate("ha")
    plan = await gen(make_message())
    sender = FakeSender()
    limiter = RateLimiter(per_minute=1, per_hour=10)
    limiter.record()
    deliver = DeliverReply(sender, FakeHistory(), limiter, gap_min=0, gap_max=0)

    assert await deliver(make_message(), plan) is False
    assert sender.sent == []


@pytest.mark.asyncio
async def test_deliver_reply_skips_empty_plan():
    sender = FakeSender()
    deliver = DeliverReply(sender, FakeHistory(), RateLimiter(5, 20))
    assert await deliver(make_message(), await make_generate("")(make_message())) is False
    assert sender.sent == []
