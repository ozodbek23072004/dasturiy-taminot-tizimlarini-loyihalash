"""Konsol interfeysi — Telegram'siz sinash uchun.

    python -m demo.cli              # .env dagi AI provayderi bilan
    python -m demo.cli --offline    # soxta AI (tarmoqsiz)

Interfeys faqat kiritish-chiqarish bilan shug'ullanadi: matnni oladi,
`ChatMessage` yasaydi va use case'larni chaqiradi. Obyektlar esa
`app.factories` orqali yasaladi — xuddi botdagi kabi.

Buyruqlar: /help, /state, /limit, /clear, /exit
"""

from __future__ import annotations

import argparse
import asyncio
import logging
import sys
from dataclasses import replace

from app.adapters.openai_provider import build_system_prompt
from app.config import get_settings
from app.domain.errors import DomainError
from app.domain.messages import ChatMessage
from app.factories import build_history, build_limiter, build_splitter, create_ai
from app.usecases.deliver_reply import DeliverReply
from app.usecases.generate_reply import GenerateReply

DEMO_RPM = 3            # demoda limit kichik — tez ko'rish uchun
DEMO_RPH = 10


class ConsoleSender:
    """MessageSender portining konsolga yozadigan bajarilishi."""

    async def typing(self, chat_id: int, seconds: float) -> None:
        print(f"   (yozmoqda... {seconds:.1f} s)")

    async def send(self, chat_id: int, text: str, reply_to: int | None = None) -> bool:
        print(f"Bot: {text}")
        return True

    async def mark_read(self, chat_id: int) -> None:
        pass


async def main() -> None:
    parser = argparse.ArgumentParser(description="Userbot yadrosi uchun konsol demo")
    parser.add_argument("--offline", action="store_true", help="tarmoqsiz soxta AI")
    args = parser.parse_args()

    sys.stdout.reconfigure(line_buffering=True)
    logging.getLogger("userbot").setLevel(logging.WARNING)

    # sozlamalarni o'zgartirish uchun `.env` ga tegish shart emas
    settings = replace(get_settings(), max_rpm=DEMO_RPM, max_rph=DEMO_RPH)
    provider = "demo" if args.offline else settings.ai_provider

    ai = create_ai(provider, settings)
    history = build_history(settings)
    limiter = build_limiter(settings)
    generate = GenerateReply(
        ai=ai,
        history=history,
        system_prompt=build_system_prompt("Ozodbek", settings.tz_name),
        splitter=build_splitter(settings),
        cps_min=settings.typing_cps_min,
        cps_max=settings.typing_cps_max,
    )
    deliver = DeliverReply(
        sender=ConsoleSender(),
        history=history,
        limiter=limiter,
        gap_min=0,
        gap_max=0,
        reply_to_chance=0,
    )

    print("=" * 56)
    print("  Userbot yadrosi — konsol demo")
    print("=" * 56)
    print(f"  AI            : {provider} → {type(ai).__name__}")
    print(f"  Tarix         : {type(history).__name__}")
    print(f"  Bo'laklash    : {type(generate.splitter).__name__}")
    print(f"  Limit         : {DEMO_RPM}/min, {DEMO_RPH}/soat")
    print("  Buyruqlar     : /help /state /limit /clear /exit")
    print("=" * 56)

    message_id = 0
    while True:
        try:
            line = input("Siz: ")
        except EOFError:
            print()
            break

        if not sys.stdin.isatty():
            print(line)                 # quvurda kiritilgan matn ko'rinmaydi

        command = line.strip().lower()
        if command in {"/exit", "/quit"}:
            break

        if command == "/help":
            print("  /state — limit holati, /limit — limit tugagan holat,")
            print("  /clear — suhbat xotirasi, /exit — chiqish")
            continue

        if command == "/state":
            state = limiter.state()
            minute_left, hour_left = state.remaining(DEMO_RPM, DEMO_RPH)
            print(f"   hisob: {state.minute_count} ta (daqiqa), "
                  f"{state.hour_count} ta (soat)")
            print(f"   qoldi: {minute_left}/{DEMO_RPM} daqiqada, "
                  f"{hour_left}/{DEMO_RPH} soatda")
            continue

        if command == "/clear":
            history.clear(1)
            print("   xotira tozalandi")
            continue

        if command == "/limit":
            for _ in range(DEMO_RPM):
                limiter.record()
            print(f"   {DEMO_RPM} ta javob qayd etildi — limit tugadi")
            probe = ChatMessage(chat_id=1, sender_id=1, text="yana bir savol")
            plan = await generate(probe)
            sent = await deliver(probe, plan)
            print("   natija:", "yuborildi" if sent else "javob o'tkazib yuborildi")
            limiter.reset()
            print("   hisoblagich tozalandi")
            continue

        # ── oddiy savol ────────────────────────────────────────────────
        message_id += 1
        try:
            message = ChatMessage(
                chat_id=1,
                sender_id=1,
                text=line,
                message_id=message_id,
            )
        except DomainError as exc:
            print(f"Xato: {type(exc).__name__}: {exc}")
            continue

        plan = await generate(message)
        if plan.is_empty:
            print("Bot: (javob bo'sh chiqdi)")
            continue
        await deliver(message, plan)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
