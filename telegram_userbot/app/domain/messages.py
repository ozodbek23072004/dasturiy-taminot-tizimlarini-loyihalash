"""Predmet sohasining obyektlari.

Bu yerdagi har bir sinf — tizimning "tili". Ular Telegram yoki OpenAI
haqida hech narsa bilmaydi: faqat o'z ma'lumotlari va o'z qoidalari.
"""

from __future__ import annotations

from dataclasses import dataclass, field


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

    @property
    def is_empty(self) -> bool:
        """Stiker, rasm, ovoz yoki bo'sh matn."""
        return not self.text.strip()

    def truncated(self, limit: int) -> "ChatMessage":
        """Matnni ruxsat etilgan uzunlikkacha qisqartiradi."""
        if len(self.text) <= limit:
            return self
        return ChatMessage(
            chat_id=self.chat_id,
            sender_id=self.sender_id,
            text=self.text[:limit],
            message_id=self.message_id,
            is_private=self.is_private,
            is_incoming=self.is_incoming,
            is_bot=self.is_bot,
            is_contact=self.is_contact,
            is_service=self.is_service,
            age_seconds=self.age_seconds,
        )


@dataclass
class BotState:
    """Doimiy saqlanadigan holat (`state.json`)."""

    ai_enabled: bool = True
    chat_off: set[int] = field(default_factory=set)

    def is_active(self, chat_id: int) -> bool:
        return self.ai_enabled and chat_id not in self.chat_off

    def set_enabled(self, value: bool) -> None:
        self.ai_enabled = value

    def toggle_chat(self, chat_id: int, enabled: bool) -> None:
        if enabled:
            self.chat_off.discard(chat_id)
        else:
            self.chat_off.add(chat_id)
