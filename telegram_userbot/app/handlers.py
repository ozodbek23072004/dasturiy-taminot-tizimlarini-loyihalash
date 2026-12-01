"""Telegram voqealari bilan ishlash (driving adapter).

Bu modul Telethon `event` obyektini yadro tiliga — `ChatMessage` ga
o'giradi, keyin use case'larni chaqiradi. Biznes qoidalari bu yerda emas:
ular `app/usecases` ichida.
"""

from __future__ import annotations

import asyncio
import random
import time
from collections import defaultdict
from datetime import datetime, timezone

from telethon import TelegramClient, events
from telethon.errors import RPCError

from app.config import DEBOUNCE, MAX_INPUT_CHARS, MAX_RPH, MAX_RPM, AI_MODEL, log
from app.container import Container
from app.domain.messages import ChatMessage


def _age_seconds(event_date: datetime | None) -> float:
    """Xabar qachon kelganini soniyalarda qaytaradi."""
    if event_date is None:
        return 0.0
    if event_date.tzinfo is None:
        event_date = event_date.replace(tzinfo=timezone.utc)
    return (datetime.now(timezone.utc) - event_date).total_seconds()


def _to_message(event: events.NewMessage.Event, sender) -> ChatMessage:
    """Telethon voqeasini yadro obyektiga aylantiradi."""
    return ChatMessage(
        chat_id=event.chat_id,
        sender_id=event.sender_id,
        text=(event.raw_text or "").strip(),
        message_id=event.id,
        is_private=bool(event.is_private),
        is_incoming=bool(event.message.out is False),
        is_bot=bool(getattr(sender, "bot", False)),
        is_contact=bool(getattr(sender, "contact", False)),
        age_seconds=_age_seconds(getattr(event, "date", None)),
    )


def register(client: TelegramClient, container: Container) -> None:
    """Handlerlarni mijozga ulaydi."""
    pending: dict[int, list[str]] = defaultdict(list)
    last_msg: dict[int, int] = {}

    @client.on(events.NewMessage(incoming=True))
    async def on_private(event: events.NewMessage.Event) -> None:
        """Kiruvchi shaxsiy xabar."""
        if not event.is_private:
            return

        sender = await event.get_sender()
        if sender is None:
            return

        message = _to_message(event, sender)
        if not container.should_reply(message, container.state):
            return

        container.stats["received"] += 1
        last_msg[message.sender_id] = message.message_id
        pending[message.sender_id].append(message.text[:MAX_INPUT_CHARS])

        # debounce: foydalanuvchi ketma-ket yozsa, hammasini bitta so'rovga jamlaymiz
        await asyncio.sleep(DEBOUNCE + random.uniform(0, 0.6))
        if last_msg.get(message.sender_id) != message.message_id:
            return

        joined = "\n".join(pending.pop(message.sender_id, []))
        if not joined.strip():
            return

        batch = ChatMessage(
            chat_id=message.chat_id,
            sender_id=message.sender_id,
            text=joined,
            message_id=message.message_id,
            is_private=True,
            is_incoming=True,
            is_contact=message.is_contact,
            age_seconds=message.age_seconds,
        )

        async with container.locks[message.chat_id]:
            try:
                plan = await container.generate(batch)
                if await container.deliver(batch, plan):
                    container.stats["answered"] += 1
                else:
                    container.stats["skipped"] += 1
            except Exception as exc:  # noqa: BLE001 — dastur to'xtab qolmasin
                container.stats["errors"] += 1
                log.error("Javob xatosi: %s: %s", type(exc).__name__, exc)

    @client.on(events.NewMessage(outgoing=True, pattern=r"^\.(ai|clear)\b\s*(.*)$"))
    async def on_command(event: events.NewMessage.Event) -> None:
        """Egasi uchun buyruqlar: .ai on/off/status, .clear."""
        command = str(event.pattern_match.group(1))
        args = (event.pattern_match.group(2) or "").strip().lower().split()
        chat_id = event.chat_id

        try:
            await event.delete()                    # suhbatdosh buyruqni ko'rmasin
        except RPCError:
            pass

        if command == "clear":
            container.history.clear(chat_id)
            log.info("Xotira tozalandi: %s", chat_id)
            return

        if not args:
            log.info("Buyruqlar: .ai on | off | on here | off here | status | .clear")
            return

        if args[0] == "status":
            uptime = int(time.time() - container.started_at)
            log.info(
                "Holat: global=%s | bu chat=%s | model=%s | limit %s/min %s/soat | "
                "uptime %s min | qabul %s, javob %s, xato %s",
                "ON" if container.state.ai_enabled else "OFF",
                "OFF" if chat_id in container.state.chat_off else "ON",
                AI_MODEL, MAX_RPM, MAX_RPH, uptime // 60,
                container.stats["received"],
                container.stats["answered"],
                container.stats["errors"],
            )
            return

        if args[0] not in {"on", "off"}:
            log.info(
                "Noma'lum parametr: %s. Foydalanish: .ai on | off | on here | off here | status",
                args[0],
            )
            return

        enabled = args[0] == "on"
        if "here" in args:
            container.state.toggle_chat(chat_id, enabled)
            log.info("Chat %s: AI %s", chat_id, "ON" if enabled else "OFF")
        else:
            container.state.set_enabled(enabled)
            log.info("Global AI: %s", "ON" if enabled else "OFF")
        container.save_state()


async def janitor(container: Container) -> None:
    """Eski suhbatlarni tozalaydi — xotira cheksiz o'smasin."""
    while True:
        await asyncio.sleep(1800)
        container.history.cleanup(container.history_ttl)
