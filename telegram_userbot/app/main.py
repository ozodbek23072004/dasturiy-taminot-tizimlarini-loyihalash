"""Ishga tushirish nuqtasi.

    python -m app.main --check     # qatlamlar va sozlamalarni tekshiradi (tarmoqsiz)
    python -m app.main             # botni ishga tushiradi

Tuzilma (L3–L5 — toza arxitektura + DI va andozalar):

    app/domain/    — obyektlar, qoidalar, bo'laklash andozalari (Strategiya)
    app/ports/     — interfeyslar: AIProvider, MessageSender, HistoryStore, StateStore
    app/usecases/  — ssenariylar: ShouldReply, GenerateReply, DeliverReply
    app/adapters/  — telethon, openai, json, xotira — portlarning bajarilishi
    app/factories.py — qaysi bajarilishni yasash (Factory) va registrlar
    app/container.py — bog'liqliklarni yig'uvchi composition root (DI)
    app/handlers.py  — Telegram voqealari (driving adapter)
"""

from __future__ import annotations

import asyncio
import sqlite3
import sys

from telethon import TelegramClient

from app.config import SESSION_PATH, get_settings, log
from app.container import Container
from app.handlers import janitor, register

LAYERS = [
    ("app/domain/", "ChatMessage, UserProfile, ReplyPlan, splitting (Strategy)"),
    ("app/ports/", "AIProvider, MessageSender, HistoryStore, StateStore, EventBus"),
    ("app/usecases/", "ShouldReply, GenerateReply, DeliverReply, DebounceBuffer"),
    ("app/adapters/", "OpenAIProvider, DemoAI, TelethonSender, Memory/Json/SqliteHistory"),
    ("app/db/", "connect/migrate — SQLite sxemasi va tranzaksiyalar"),
    ("app/events/", "AsyncEventBus, LogListener, StatsListener"),
    ("app/factories.py", "Factory — provayder, tarix va bo'laklashni tanlaydi"),
    ("app/container.py", "composition root — bog'liqliklarni uzatadi (DI)"),
    ("app/handlers.py", "Telegram voqealari → ChatMessage"),
    ("app/main.py", "ishga tushirish nuqtasi"),
]


def print_check() -> int:
    """`--check` rejimi: qatlamlar va sozlamalar holatini ko'rsatadi."""
    settings = get_settings()
    container = Container()                 # Telegram mijozisiz — faqat yadro
    session_exists = SESSION_PATH.with_suffix(".session").exists()
    session_note = "bor" if session_exists else "yo'q"

    rows = [
        ("API_ID", str(settings.api_id) if settings.api_id else "— ko'rsatilmagan"),
        ("API_HASH", "•" * 8 + " o'rnatilgan" if settings.api_hash else "— ko'rsatilmagan"),
        ("Sessiya fayli", f"{SESSION_PATH.name}.session ({session_note})"),
        ("AI kalitlar", f"{len(settings.ai_keys)} ta"),
        ("Model", settings.ai_model),
        ("Limit", f"{settings.max_rpm}/min, {settings.max_rph}/soat"),
        ("Debounce", f"{settings.debounce} s"),
        ("Xotira TTL", f"{settings.history_ttl // 3600} soat"),
        ("Faqat kontaktlar", "ha" if settings.only_contacts else "yo'q"),
        ("Global AI", "ON" if container.state.ai_enabled else "OFF"),
    ]

    print("=" * 64)
    print("  Telegram AI Userbot — qatlamlar tekshiruvi (L5)")
    print("=" * 64)
    for label, value in rows:
        print(f"  {label:<17}: {value}")
    print("-" * 64)
    print("  Bog'liqliklar (DI):")
    print(f"    AI provayder      : {settings.ai_provider} → "
          f"{type(container.ai).__name__}")
    print(f"    Tarix             : {settings.history_backend} → "
          f"{type(container.history).__name__}")
    print(f"    Bo'laklash        : {settings.split_strategy} → "
          f"{type(container.splitter).__name__}")
    print(f"    Limit             : {container.limiter.per_minute}/min, "
          f"{container.limiter.per_hour}/soat")
    print(f"    Javob qoidasi     : age ≤ "
          f"{container.should_reply.policy.max_age_seconds} s, "
          f"chance {container.should_reply.policy.reply_chance}")
    print("-" * 64)
    print("  Qatlamlar:")
    for path, purpose in LAYERS:
        print(f"    {path:<19} — {purpose}")
    print("=" * 64)

    if not settings.api_id or not settings.api_hash:
        print("  ! API_ID / API_HASH ko'rsatilmagan — bot ishga tushmaydi.")
        return 1

    print("  Bog'lanishlar tayyor. Ishga tushirish: python -m app.main")
    return 0


async def main() -> None:
    """Telegram'ga ulanadi va uzilishgacha ishlaydi."""
    settings = get_settings()
    if not settings.api_id or not settings.api_hash:
        raise SystemExit("API_ID / API_HASH .env faylda ko'rsatilmagan.")
    if not settings.ai_keys:
        log.warning("AI_API_KEY yo'q — bot ishlaydi, lekin javob bera olmaydi.")

    client = TelegramClient(str(SESSION_PATH), settings.api_id, settings.api_hash)
    container = Container(client, settings)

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
    log.info("Ulanish OK: %s (@%s) | model: %s",
             me.first_name, me.username, settings.ai_model)
    log.info("Kalitlar: %d | limit: %d/min, %d/soat | debounce %.1f s",
             len(settings.ai_keys), settings.max_rpm, settings.max_rph,
             settings.debounce)
    log.info("Global AI: %s | faqat kontaktlar: %s",
             "ON" if container.state.ai_enabled else "OFF",
             "ha" if settings.only_contacts else "yo'q")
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
    """Buyruq qatorini o'qib, `--check` yoki botni ishga tushiradi."""
    if "--check" in sys.argv:
        raise SystemExit(print_check())
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        log.info("To'xtatildi (Ctrl+C).")


if __name__ == "__main__":
    run()
