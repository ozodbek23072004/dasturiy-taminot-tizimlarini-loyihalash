"""L5: DI, Factory, Strategy, Repository va Singleton uchun testlar.

Testlarda `.env` o'qilmaydi va tarmoqqa chiqilmaydi: sozlamalar qo'lda
yasalaadi, provayder esa soxta. Aynan shu — Dependency Injection foydasi.
"""

import pytest

from app.adapters.demo_ai import DemoAI
from app.adapters.json_history import JsonHistory
from app.adapters.memory_history import MemoryHistory
from app.config import Settings, get_settings
from app.container import Container
from app.domain.messages import ChatMessage
from app.domain.splitting import ParagraphSplit, SmartSplit, WholeReply
from app.factories import (
    build_history,
    build_splitter,
    create_ai,
)
from app.usecases.generate_reply import GenerateReply

LONG_ANSWER = (
    "Bugun ertalab darsga bordim. "
    "Keyin kutubxonada ikki soat ishladim. "
    "Kechqurun do'stlar bilan choy ichdik. "
    "Ertaga rejam hali aniq emas."
)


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

    def get(self, user_id: int) -> list[dict]:
        return list(self.items.get(user_id, []))

    def append(self, user_id: int, user_text: str, assistant_text: str) -> None:
        self.items.setdefault(user_id, []).extend(
            [
                {"role": "user", "content": user_text},
                {"role": "assistant", "content": assistant_text},
            ]
        )

    def clear(self, chat_id: int) -> None:
        self.items.pop(chat_id, None)

    def cleanup(self, ttl_seconds: int) -> int:
        return 0


def message(text: str = "Salom, nima gap?") -> ChatMessage:
    return ChatMessage(chat_id=1, sender_id=2, text=text, message_id=1)


# ── Singleton: Settings ──────────────────────────────────────────────────────
def test_settings_is_a_singleton():
    assert get_settings() is get_settings()


def test_settings_is_immutable():
    settings = Settings()
    with pytest.raises(Exception):
        settings.max_rpm = 100          # frozen dataclass


# ── Factory ─────────────────────────────────────────────────────────────────
def test_factory_creates_demo_provider():
    assert isinstance(create_ai("demo", Settings()), DemoAI)


def test_factory_rejects_unknown_provider():
    with pytest.raises(ValueError) as exc:
        create_ai("chatgpt-9000", Settings())
    assert "openai" in str(exc.value)


def test_factory_switches_history_backend(monkeypatch, tmp_path):
    monkeypatch.setattr("app.factories.HISTORY_FILE", tmp_path / "history.json")

    assert isinstance(
        build_history(Settings(history_backend="memory")), MemoryHistory
    )
    assert isinstance(build_history(Settings(history_backend="json")), JsonHistory)


def test_factory_builds_chosen_strategy():
    assert isinstance(build_splitter(Settings(split_strategy="whole")), WholeReply)
    assert isinstance(build_splitter(Settings(split_strategy="smart")), SmartSplit)
    assert isinstance(
        build_splitter(Settings(split_strategy="paragraph")), ParagraphSplit
    )


# ── Strategy ────────────────────────────────────────────────────────────────
def test_strategies_split_the_same_text_differently():
    assert len(WholeReply().split(LONG_ANSWER)) == 1
    assert len(SmartSplit(soft_limit=40).split(LONG_ANSWER)) > 1
    assert len(ParagraphSplit().split("birinchi\n\nikkinchi\n\nuchinchi")) == 3


def test_smart_split_respects_max_parts():
    parts = SmartSplit(max_parts=2, soft_limit=20).split(LONG_ANSWER)
    assert len(parts) == 2


@pytest.mark.asyncio
async def test_generate_reply_uses_injected_strategy():
    gen = GenerateReply(
        ai=FakeAI(LONG_ANSWER),
        history=FakeHistory(),
        system_prompt="SYS",
        splitter=WholeReply(),
    )
    plan = await gen(message())
    assert plan.part_count == 1

    gen.splitter = SmartSplit(soft_limit=30)
    plan = await gen(message())
    assert plan.part_count > 1


# ── Repository: JsonHistory ─────────────────────────────────────────────────
def test_json_history_survives_restart(tmp_path):
    path = tmp_path / "history.json"
    first = JsonHistory(path, size=10)
    first.append(7, "salom", "salom, qalaysan?")

    second = JsonHistory(path, size=10)      # qayta ishga tushgandek
    assert second.get(7) == [
        {"role": "user", "content": "salom"},
        {"role": "assistant", "content": "salom, qalaysan?"},
    ]


def test_json_history_keeps_window_size(tmp_path):
    history = JsonHistory(tmp_path / "history.json", size=4)
    for i in range(5):
        history.append(1, f"savol {i}", f"javob {i}")

    messages = history.get(1)
    assert len(messages) == 4
    assert messages[-1]["content"] == "javob 4"


def test_json_history_clear_and_cleanup(tmp_path):
    history = JsonHistory(tmp_path / "history.json", size=4)
    history.append(1, "salom", "javob")
    history.clear(1)

    assert history.get(1) == []
    assert history.cleanup(ttl_seconds=0) == 0


# ── Dependency Injection: Container ─────────────────────────────────────────
def test_container_takes_settings_from_outside():
    settings = Settings(
        ai_provider="demo",
        history_backend="memory",
        split_strategy="paragraph",
        max_rpm=2,
        max_rph=5,
        reply_chance=0.5,
    )
    container = Container(settings=settings)

    assert isinstance(container.ai, DemoAI)
    assert isinstance(container.history, MemoryHistory)
    assert isinstance(container.splitter, ParagraphSplit)
    assert container.limiter.per_minute == 2
    assert container.limiter.per_hour == 5
    assert container.should_reply.policy.reply_chance == 0.5
