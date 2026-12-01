"""Oltiyoqlama arxitektura demosi — tarmoqsiz, Telegram'siz.

Bu skript `python scripts/demo_hexagon.py` bilan ishga tushadi va
javob tayyorlash zanjirini ko'rsatadi:

    ChatMessage → ShouldReply → GenerateReply → DeliverReply

AI va Telegram o'rniga soxta obyektlar beriladi, shuning uchun internet
ham, API kalit ham kerak emas. Aynan shu — portlar ajratilishining foydasi.
"""

from __future__ import annotations

import asyncio
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.adapters.memory_history import MemoryHistory
from app.domain.messages import BotState, ChatMessage
from app.domain.rate_limit import RateLimiter
from app.usecases.deliver_reply import DeliverReply
from app.usecases.generate_reply import GenerateReply
from app.usecases.should_reply import ReplyPolicy, ShouldReply


class FakeAI:
    """AIProvider portining soxta bajarilishi."""

    async def complete(self, messages: list[dict]) -> str:
        return (
            "Yaxshi, rahmat. Bugun darslar ertaroq tugadi. "
            "Kechqurun kutubxonaga boraman, o'zing nima qilasan?"
        )


class ConsoleSender:
    """MessageSender portining konsolga yozadigan bajarilishi."""

    async def typing(self, chat_id: int, seconds: float) -> None:
        print(f"   [chat {chat_id}] «yozmoqda...» {seconds:.1f} s")

    async def send(self, chat_id: int, text: str, reply_to: int | None = None) -> bool:
        print(f"   → {text}")
        return True

    async def mark_read(self, chat_id: int) -> None:
        print(f"   [chat {chat_id}] o'qilgan deb belgilandi")


async def main() -> None:
    sys.stdout.reconfigure(line_buffering=True)
    logging.getLogger("userbot").setLevel(logging.WARNING)
    state = BotState()
    policy = ShouldReply(
        ReplyPolicy(max_age_seconds=300, reply_chance=1.0, ignored_ids=frozenset({777000}))
    )
    history = MemoryHistory(size=12)

    generate = GenerateReply(
        ai=FakeAI(),
        history=history,
        system_prompt="Sen oddiy odamsan.",
        soft_limit=45,
        cps_min=20.0,
        cps_max=20.0,
    )
    deliver = DeliverReply(
        sender=ConsoleSender(),
        history=history,
        limiter=RateLimiter(per_minute=6, per_hour=60),
        gap_min=0,
        gap_max=0,
        reply_to_chance=0.0,
    )

    incoming = ChatMessage(chat_id=1, sender_id=2, text="Salom, ishlaring qalay?", message_id=7)

    print("1) ShouldReply — xabar javobga loyiqmi?")
    print(f"   natija: {policy(incoming, state)}")
    print("\n2) GenerateReply — javob rejasi tayyorlanadi")
    plan = await generate(incoming)
    print(f"   bo'laklar: {plan.part_count}, belgi: {plan.total_chars}, "
          f"yozish: {plan.total_typing_seconds:.1f} s")
    print("\n3) DeliverReply — yuborish")
    sent = await deliver(incoming, plan)
    print(f"   natija: {sent}")
    print(f"\n4) Xotira: {len(history.get(incoming.sender_id))} ta yozuv saqlandi")
    print(f"   limit: {deliver.limiter.counts()} (daqiqa, soat)")


if __name__ == "__main__":
    asyncio.run(main())
