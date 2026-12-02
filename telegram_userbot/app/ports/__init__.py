"""Portlar — yadro tashqi dunyo bilan faqat shu shartnomalar orqali gaplashadi.

Port — bu interfeys (Protocol). Uni kim bajarishini yadro bilmaydi:
OpenAI bo'ladimi, soxta provaydermi, farqi yo'q.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from typing import Protocol

from app.domain.events import Event
from app.domain.messages import BotState

EventHandler = Callable[[Event], Awaitable[None] | None]


class AIProvider(Protocol):
    """Matn generatsiyasi xizmati."""

    async def complete(self, messages: list[dict]) -> str:
        """Suhbat tarixiga asoslanib javob matnini qaytaradi."""
        ...


class MessageSender(Protocol):
    """Xabar yuborish xizmati (Telegram, konsol yoki test uchun soxta)."""

    async def typing(self, chat_id: int, seconds: float) -> None:
        """«yozmoqda...» holatini ko'rsatadi."""
        ...

    async def send(self, chat_id: int, text: str, reply_to: int | None = None) -> bool:
        """Xabar yuboradi. Muvaffaqiyatli bo'lsa True."""
        ...

    async def mark_read(self, chat_id: int) -> None:
        """Chatdagi xabarlarni o'qilgan deb belgilaydi."""
        ...


class HistoryStore(Protocol):
    """Suhbat tarixini saqlash."""

    def get(self, user_id: int) -> list[dict]:
        """Chat tarixini qaytaradi."""
        ...

    def append(self, user_id: int, user_text: str, assistant_text: str) -> None:
        """Suhbatga savol va javobni qo'shadi."""
        ...

    def clear(self, chat_id: int) -> None:
        """Chat tarixini o'chiradi."""
        ...

    def chats(self) -> list[int]:
        """Tarixi bor chatlar ro'yxati."""
        ...

    def cleanup(self, ttl_seconds: int) -> int:
        """Muddati o'tgan suhbatlarni tozalaydi, sonini qaytaradi."""
        ...


class StateStore(Protocol):
    """`.ai on/off` holatini doimiy saqlash."""

    def load(self) -> BotState:
        """Saqlangan holatni o'qiydi."""
        ...

    def save(self, state: BotState) -> None:
        """Holatni saqlaydi."""
        ...


class EventBus(Protocol):
    """Hodisalarni e'lon qilish va tinglash (publish/subscribe)."""

    def subscribe(self, event_type: type[Event], handler: EventHandler) -> None:
        """Ishlovchini hodisa turiga obuna qiladi."""
        ...

    async def publish(self, event: Event) -> int:
        """Hodisani barcha obunachilarga yetkazadi, sonini qaytaradi."""
        ...
