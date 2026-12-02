"""Telegram adapteri (Telethon).

Tizimda telethon import qilinadigan yagona joy — shu fayl. Port
app.ports.MessageSender: typing / send / mark_read.
"""

from __future__ import annotations

import asyncio
import random

from telethon import TelegramClient
from telethon.errors import FloodWaitError, RPCError

from app.config import log


class TelethonSender:
    """MessageSender portining Telethon orqali bajarilishi."""

    def __init__(self, client: TelegramClient, read_pause: tuple[float, float] = (0.3, 1.1)) -> None:
        self.client = client
        self.read_pause = read_pause

    async def typing(self, chat_id: int, seconds: float) -> None:
        """Qisqa o'qish pauzasi + «yozmoqda...» holati."""
        await asyncio.sleep(random.uniform(*self.read_pause))
        async with self.client.action(chat_id, "typing"):
            await asyncio.sleep(max(seconds, 0.2))

    async def send(self, chat_id: int, text: str, reply_to: int | None = None) -> bool:
        """FloodWait bo'lsa kutib qayta yuboradi (3 martagacha)."""
        kwargs = {"reply_to": reply_to} if reply_to else {}
        for attempt in range(3):
            try:
                await self.client.send_message(chat_id, text, **kwargs)
                return True
            except FloodWaitError as exc:
                log.warning("FloodWait: %s s kutamiz", exc.seconds)
                if attempt == 2:
                    return False
                await asyncio.sleep(min(exc.seconds + 2, 120))
            except RPCError as exc:
                log.error("Yuborishda RPC xatosi: %s", exc)
                return False
        return False

    async def mark_read(self, chat_id: int) -> None:
        """Chatdagi xabarlarni o'qilgan deb belgilaydi."""
        try:
            await self.client.send_read_acknowledge(chat_id)
        except RPCError:
            pass
