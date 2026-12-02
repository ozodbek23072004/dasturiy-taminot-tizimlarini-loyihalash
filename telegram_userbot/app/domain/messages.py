"""Predmet sohasining obyektlari.

Bu yerdagi har bir sinf — tizimning "tili". Ular Telegram yoki OpenAI
haqida hech narsa bilmaydi: faqat o'z ma'lumotlari va o'z qoidalari.

Har bir obyekt yaratilishida o'zini tekshiradi (validatsiya). Shu tufayli
noto'g'ri ma'lumot bilan ishlaydigan kod umuman paydo bo'lmaydi.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace

from app.domain.errors import (
    EmptyMessageError,
    InvalidChatError,
    InvalidUserError,
    MessageTooLongError,
)

# Telegram matnli xabarining amaliy chegarasi
MAX_TEXT_LENGTH = 4096


@dataclass(frozen=True)
class ChatMessage:
    """Kelgan xabar (domain ko'rinishida, Telethon obyekti emas).

    Adapter Telethon'dan kelgan `event` ni shu obyektga aylantiradi.
    Shu tufayli use case'lar Telegram'ga bog'lanmaydi.
    """

    chat_id: int
    sender_id: int
    text: str
    message_id: int = 0
    is_private: bool = True
    is_incoming: bool = True
    is_bot: bool = False
    is_contact: bool = False
    is_service: bool = False
    age_seconds: float = 0.0

    def __post_init__(self) -> None:
        if not isinstance(self.chat_id, int) or self.chat_id <= 0:
            raise InvalidChatError(
                f"chat_id musbat butun son bo'lishi kerak, berildi: {self.chat_id!r}"
            )
        if not isinstance(self.sender_id, int) or self.sender_id <= 0:
            raise InvalidUserError(
                f"sender_id musbat butun son bo'lishi kerak, berildi: {self.sender_id!r}"
            )
        if not isinstance(self.text, str):
            raise EmptyMessageError("xabar matni satr bo'lishi kerak")
        if not self.text.strip():
            raise EmptyMessageError("bo'sh xabar yuborib bo'lmaydi")
        if len(self.text) > MAX_TEXT_LENGTH:
            raise MessageTooLongError(
                f"xabar {MAX_TEXT_LENGTH} belgidan oshmasligi kerak "
                f"(berildi: {len(self.text)})"
            )
        if self.age_seconds < 0:
            raise InvalidUserError("xabar yoshi manfiy bo'lishi mumkin emas")

    def truncated(self, limit: int) -> "ChatMessage":
        """Matnni ruxsat etilgan uzunlikkacha qisqartiradi."""
        if len(self.text) <= limit:
            return self
        return replace(self, text=self.text[:limit])


@dataclass
class BotState:
    """Doimiy saqlanadigan holat (`state.json`)."""

    ai_enabled: bool = True
    chat_off: set[int] = field(default_factory=set)

    def is_active(self, chat_id: int) -> bool:
        """Shu chatda AI yoqilganmi."""
        return self.ai_enabled and chat_id not in self.chat_off

    def set_enabled(self, value: bool) -> None:
        """Chat uchun AI'ni yoqadi yoki o'chiradi."""
        self.ai_enabled = value

    def toggle_chat(self, chat_id: int, enabled: bool) -> None:
        """Chat holatini teskarisiga o'giradi."""
        if enabled:
            self.chat_off.discard(chat_id)
        else:
            self.chat_off.add(chat_id)
