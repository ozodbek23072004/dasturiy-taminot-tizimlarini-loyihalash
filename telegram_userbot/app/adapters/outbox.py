"""Yuborilgan xabarlarni yig'ib boruvchi sender.

`MessageSender` portining bajarilishi: Telegram o'rniga xabarni xotirada
saqlaydi. REST API va testlar uchun qulay — tarmoq kerak emas, lekin
`DeliverReply` yo'li haqiqiy bo'lib qoladi (typing, bo'laklar, tarix).
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class SentMessage:
    """Yuborilgan xabar yozuvi."""
    chat_id: int
    text: str
    reply_to: int | None = None


class OutboxSender:
    """Xabarlarni `sent` ro'yxatiga yozadi."""

    def __init__(self) -> None:
        self.sent: list[SentMessage] = []
        self.typing_calls: list[tuple[int, float]] = []
        self.read: list[int] = []

    async def typing(self, chat_id: int, seconds: float) -> None:
        """«Yozmoqda...» chaqiruvini qayd etadi."""
        self.typing_calls.append((chat_id, seconds))

    async def send(self, chat_id: int, text: str, reply_to: int | None = None) -> bool:
        """Xabarni ro'yxatga qo'shadi va `True` qaytaradi."""
        self.sent.append(SentMessage(chat_id=chat_id, text=text, reply_to=reply_to))
        return True

    async def mark_read(self, chat_id: int) -> None:
        """O'qilgan chatni qayd etadi."""
        self.read.append(chat_id)

    def clear(self) -> None:
        """To'plangan yozuvlarni tozalaydi."""
        self.sent.clear()
        self.typing_calls.clear()
        self.read.clear()
