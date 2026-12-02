"""Birlik va integratsion testlar uchun umumiy sozlama.

Bu yerdagi fixture'lar har bir testni izolyatsiya qiladi: baza va holat
vaqtinchalik jildda yaratiladi, yuboruvchi esa tarmoqqa chiqmaydi.
Shu tufayli testlar bir-biriga va haqiqiy `userbot.db` ga tegmaydi.
"""

from __future__ import annotations

import pytest

from app.config import Settings
from app.container import Container
from app.domain.messages import ChatMessage


class FakeSender:
    """`MessageSender` portining testdagi bajarilishi.

    Telegram o'rniga yuborilgan xabarlarni ro'yxatga yig'adi — shunda
    natijani tekshirish uchun tarmoq ham, mijoz ham kerak bo'lmaydi.
    """

    def __init__(self) -> None:
        self.sent: list[dict] = []
        self.read: list[int] = []
        self.typing_calls: list[tuple[int, float]] = []

    async def typing(self, chat_id: int, seconds: float) -> None:
        """«yozmoqda...» chaqiruvini eslab qoladi."""
        self.typing_calls.append((chat_id, seconds))

    async def send(self, chat_id: int, text: str, reply_to: int | None = None) -> bool:
        """Xabarni ro'yxatga qo'shadi va muvaffaqiyatli deb qaytaradi."""
        self.sent.append({"chat_id": chat_id, "text": text, "reply_to": reply_to})
        return True

    async def mark_read(self, chat_id: int) -> None:
        """O'qilgan chatni eslab qoladi."""
        self.read.append(chat_id)


@pytest.fixture
def fast_settings(tmp_path, monkeypatch) -> Settings:
    """Tez va izolyatsiyalangan sozlamalar: SQLite vaqtinchalik jildda."""
    monkeypatch.setattr("app.factories.DB_FILE", tmp_path / "userbot.db")
    monkeypatch.setattr("app.factories.STATE_FILE", tmp_path / "state.json")
    monkeypatch.setattr("app.factories.HISTORY_FILE", tmp_path / "history.json")
    return Settings(
        ai_provider="demo",
        history_backend="sqlite",
        max_rpm=100,
        max_rph=1000,
        deliver_gap_min=0.0,
        deliver_gap_max=0.0,
        reply_to_chance=0.0,
        debounce=0.0,
    )


@pytest.fixture
def fake_sender() -> FakeSender:
    """Bo'sh soxta yuboruvchi."""
    return FakeSender()


@pytest.fixture
def container(fast_settings, fake_sender):
    """Haqiqiy `Container`, faqat AI demo va yuboruvchi soxta."""
    built = Container(settings=fast_settings, sender=fake_sender)
    built.bind_user("Test")
    yield built
    if hasattr(built.history, "close"):
        built.history.close()


@pytest.fixture
def message() -> ChatMessage:
    """Oddiy kiruvchi shaxsiy xabar."""
    return ChatMessage(
        chat_id=7,
        sender_id=7,
        text="Salom, nima gap?",
        message_id=1,
    )


def pytest_collection_modifyitems(config, items):
    """Belgilanmagan testlar avtomatik birlik testi hisoblanadi."""
    for item in items:
        marks = {mark.name for mark in item.iter_markers()}
        if not marks & {"unit", "integration"}:
            item.add_marker(pytest.mark.unit)