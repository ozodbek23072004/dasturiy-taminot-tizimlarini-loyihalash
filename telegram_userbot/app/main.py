"""Ishga tushirish nuqtasi.

    python -m app.main --check     # qatlamlar va sozlamalarni tekshiradi (tarmoqsiz)
    python -m app.main             # botni ishga tushiradi

Tuzilma (L3 — toza va oltiyoqlama arxitektura):

    app/domain/    — obyektlar va qoidalar (tashqi kutubxonasiz)
    app/ports/     — interfeyslar: AIProvider, MessageSender, HistoryStore, StateStore
    app/usecases/  — ssenariylar: ShouldReply, GenerateReply, DeliverReply
    app/adapters/  — telethon, openai, json, xotira — portlarning bajarilishi
    app/container.py — barcha qismlarni yig'uvchi composition root
    app/handlers.py  — Telegram voqealari (driving adapter)
"""

from __future__ import annotations

import asyncio
import sqlite3
import sys

from telethon import TelegramClient

from app.config import (
    AI_KEYS,
    AI_MODEL,
    API_HASH,
    API_ID,
    DEBOUNCE,
    HISTORY_TTL,
    MAX_RPH,
    MAX_RPM,
    ONLY_CONTACTS,
    SESSION_PATH,
    log,
)
from app.container import Container
from app.handlers import janitor, register

LAYERS = [
    ("app/domain/", "ChatMessage, BotState, ReplyPlan, RateLimiter, text"),
    ("app/ports/", "AIProvider, MessageSender, HistoryStore, StateStore"),
    ("app/usecases/", "ShouldReply, GenerateReply, DeliverReply"),
    ("app/adapters/", "OpenAIProvider, TelethonSender, MemoryHistory, JsonStateStore"),
    ("app/container.py", "composition root — obyektlarni yig'adi"),
    ("app/handlers.py", "Telegram voqealari → ChatMessage"),
    ("app/main.py", "ishga tushirish nuqtasi"),
]


def print_check() -> int:
    """`--check` rejimi: qatlamlar va sozlamalar holatini ko'rsatadi."""
    container = Container()                 # Telegram mijozisiz — faqat yadro
    session_exists = SESSION_PATH.with_suffix(".session").exists()
    session_note = "bor" if session_exists else "yo'q"

    rows = [
        ("API_ID", str(API_ID) if API_ID else "— ko'rsatilmagan"),
        ("API_HASH", "•" * 8 + " o'rnatilgan" if API_HASH else "— ko'rsatilmagan"),
        ("Sessiya fayli", f"{SESSION_PATH.name}.session ({session_note})"),
        ("AI kalitlar", f"{len(AI_KEYS)} ta"),
        ("Model", AI_MODEL),
        ("Limit", f"{MAX_RPM}/min, {MAX_RPH}/soat"),
        ("Debounce", f"{DEBOUNCE} s"),
        ("Xotira TTL", f"{HISTORY_TTL // 3600} soat"),
        ("Faqat kontaktlar", "ha" if ONLY_CONTACTS else "yo'q"),
        ("Global AI", "ON" if container.state.ai_enabled else "OFF"),
    ]

    print("=" * 64)
    print("  Telegram AI Userbot — qatlamlar tekshiruvi (L3)")
    print("=" * 64)
    for label, value in rows:
        print(f"  {label:<17}: {value}")
    print("-" * 64)
    print("  Qatlamlar:")
    for path, purpose in LAYERS:
        print(f"    {path:<19} — {purpose}")
    print("-" * 64)
    print(f"  AI provayder      : {container.ai.key_count} kalit, "
          f"{container.ai.model}")
    print(f"  Rate limiter      : {container.limiter.per_minute}/min, "
          f"{container.limiter.per_hour}/soat")
    print(f"  Javob qoidasi     : age ≤ {container.should_reply.policy.max_age_seconds} s, "
          f"chance {container.should_reply.policy.reply_chance}")
    print("=" * 64)

    if not API_ID or not API_HASH:
        print("  ! API_ID / API_HASH ko'rsatilmagan — bot ishga tushmaydi.")
        return 1

    print("  Bog'lanishlar tayyor. Ishga tushirish: python -m app.main")
    return 0


async def main() -> None:
    """Telegram'ga ulanadi va uzilishgacha ishlaydi."""
    if not API_ID or not API_HASH:
        raise SystemExit("API_ID / API_HASH .env faylda ko'rsatilmagan.")
    if not AI_KEYS:
        log.warning("AI_API_KEY yo'q — bot ishlaydi, lekin javob bera olmaydi.")

    client = TelegramClient(str(SESSION_PATH), API_ID, API_HASH)
    container = Container(client)

    try:
        await client.start()
    except sqlite3.OperationalError as exc:
        raise SystemExit(
            f"Sessiya fayli boshqa jarayon tomonidan band ({exc}).\n"
            "Ehtimol bot allaqachon boshqa terminalda ishlayapti — uni to'xtating."
        ) from exc

    me = await client.get_me()
    container.bind_user(me.first_name or "Men")

    log.info("─" * 62)
    log.info("Ulanish OK: %s (@%s) | model: %s", me.first_name, me.username, AI_MODEL)
    log.info("Kalitlar: %d | limit: %d/min, %d/soat | debounce %.1f s",
             len(AI_KEYS), MAX_RPM, MAX_RPH, DEBOUNCE)
    log.info("Global AI: %s | faqat kontaktlar: %s",
             "ON" if container.state.ai_enabled else "OFF",
             "ha" if ONLY_CONTACTS else "yo'q")
    log.info("Buyruqlar: .ai on | .ai off | .ai on here | .ai off here | .ai status | .clear")
    log.info("─" * 62)

    register(client, container)
    asyncio.create_task(janitor(container))
    try:
        await client.run_until_disconnected()
    finally:
        container.save_state()
        await client.disconnect()
        log.info("To'xtatildi.")


def run() -> None:
    if "--check" in sys.argv:
        raise SystemExit(print_check())
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        log.info("To'xtatildi (Ctrl+C).")


if __name__ == "__main__":
    run()
