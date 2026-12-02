"""Hodisalar shinasi demosi.

    python scripts/demo_events.py

Skript haqiqiy `AsyncEventBus` ni yasaydi, uchta ishlovchi obuna qiladi va
hodisalarni e'lon qiladi. Oxirida bitta ishlovchi ataylab xato beradi —
qolganlari hodisani baribir olishini ko'rsatish uchun.
"""

from __future__ import annotations

import asyncio
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.domain.events import Event, MessageReceived, ReplyDelivered, ReplyGenerated
from app.events import AsyncEventBus, LogListener, StatsListener

logging.getLogger("userbot").setLevel(logging.CRITICAL)

CHAT = 7


def on_delivered(event: ReplyDelivered) -> None:
    """Oddiy (sinxron) ishlovchi — faqat yetkazilgan javobga obuna."""
    print(f"  on_delivered: chat {event.chat_id}, {event.parts} bo'lak, "
          f"{event.chars} belgi")


def boom(event: ReplyDelivered) -> None:
    """Ataylab buzilgan ishlovchi — izolyatsiyani ko'rsatish uchun."""
    raise RuntimeError("buzilgan ishlovchi")


async def main() -> None:
    bus = AsyncEventBus()
    log_listener = LogListener()
    stats = StatsListener()

    bus.subscribe(Event, log_listener)
    bus.subscribe(Event, stats)
    bus.subscribe(ReplyDelivered, on_delivered)

    print("Hodisalar shinasi — publish/subscribe")
    print("=" * 70)
    print(f"Obunachilar: {bus.subscribers()} ta "
          f"(Event → {bus.subscribers(Event)}, "
          f"ReplyDelivered → {bus.subscribers(ReplyDelivered)})")

    events = [
        MessageReceived(chat_id=CHAT, sender_id=CHAT, text_length=42),
        ReplyGenerated(chat_id=CHAT, parts=2, chars=84),
        ReplyDelivered(chat_id=CHAT, parts=2, chars=84),
    ]

    print("-" * 70)
    for event in events:
        delivered = await bus.publish(event)
        print(f"publish({event.name:<15}) → {delivered} ta ishlovchi")

    print("-" * 70)
    print(f"LogListener ko'rgan : {log_listener.seen}")
    print(f"Statistika          : {stats.snapshot()}")
    print(f"Jami e'lon qilindi  : {bus.published}")

    print("-" * 70)
    print("Xato izolyatsiyasi: bitta ishlovchi yiqilsa")
    bus.subscribe(ReplyDelivered, boom)
    delivered = await bus.publish(
        ReplyDelivered(chat_id=CHAT, parts=1, chars=20)
    )
    print(f"  publish(ReplyDelivered) → {delivered} ta ishlovchi (boom hisobga olinmadi)")
    print(f"  xatolar: {bus.errors}")
    print(f"  LogListener baribir oldi: {log_listener.seen[-1]}")
    print("=" * 70)


if __name__ == "__main__":
    asyncio.run(main())
