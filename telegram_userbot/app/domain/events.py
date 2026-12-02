"""Domen hodisalari — tizimda sodir bo'lgan faktlar.

Hodisa o'tmishni bildiradi, shuning uchun `frozen`: uni hech kim
o'zgartirmaydi. Hodisani kim tinglashi yadro uchun muhim emas — shu
tufayli `DeliverReply` jurnal, statistika yoki tashqi veb-hook haqida
bilmaydi, faqat "javob yuborildi" deb e'lon qiladi.

Hodisalar nomi sinf nomidan olinadi (`ReplyDelivered` → `ReplyDelivered`),
shuning uchun alohida `type` maydoni kerak emas.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field


@dataclass(frozen=True, kw_only=True)
class Event:
    """Barcha hodisalarning asosi: qachon sodir bo'lgani."""

    occurred_at: float = field(default_factory=time.time)

    @property
    def name(self) -> str:
        """Hodisa nomi — sinf nomi bilan bir xil."""
        return type(self).__name__


@dataclass(frozen=True, kw_only=True)
class MessageReceived(Event):
    """Xabar qabul qilindi va javobga loyiq deb topildi."""

    chat_id: int
    sender_id: int
    text_length: int


@dataclass(frozen=True, kw_only=True)
class ReplyGenerated(Event):
    """AI javobi tayyorlandi va bo'laklarga ajratildi."""

    chat_id: int
    parts: int
    chars: int


@dataclass(frozen=True, kw_only=True)
class ReplyDelivered(Event):
    """Javob yuborildi va tarixga yozildi."""

    chat_id: int
    parts: int
    chars: int


@dataclass(frozen=True, kw_only=True)
class ReplySkipped(Event):
    """Javob yuborilmadi — sababi bilan."""

    chat_id: int
    reason: str


@dataclass(frozen=True, kw_only=True)
class HistoryCleared(Event):
    """Chat suhbat xotirasi tozalandi."""

    chat_id: int
