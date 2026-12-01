"""Ishga tushirish nuqtasi.

    python -m app.main --check     # faqat konfiguratsiyani tekshiradi (tarmoqqa chiqmaydi)
    python -m app.main             # botni ishga tushiradi
"""

from __future__ import annotations

import asyncio
import sqlite3
import sys

from app.config import (
    AI_KEYS,
    AI_MODEL,
    API_HASH,
    API_ID,
    DEBOUNCE,
    MAX_RPH,
    MAX_RPM,
    ONLY_CONTACTS,
    SESSION_PATH,
    STATE_FILE,
    log,
)
from app.core import memory
from app.services import ai
from app.services.telegram import client, janitor

MODULES = [
    ("app/config.py", "sozlamalar, .env, logging"),
    ("app/core/limits.py", "anti-ban: daqiqa/soat limiti"),
    ("app/core/memory.py", "suhbat xotirasi va state.json"),
    ("app/services/ai.py", "AI provayder, kalitlar rotatsiyasi"),
    ("app/services/telegram.py", "Telethon mijozi va handlerlar"),
    ("app/utils/text.py", "javobni bo'laklash"),
    ("app/main.py", "ishga tushirish nuqtasi"),
]


def print_check() -> int:
    """`--check` rejimi: tuzilma va sozlamalar holatini ko'rsatadi."""
    session_exists = SESSION_PATH.with_suffix(".session").exists()

    rows = [
        ("API_ID", str(API_ID) if API_ID else "— ko'rsatilmagan"),
        ("API_HASH", "•" * 8 + " o'rnatilgan" if API_HASH else "— ko'rsatilmagan"),
        ("Sessiya fayli", f"{SESSION_PATH.name}.session "
                          f"({'bor' if session_exists else 'yoq'})"),
        ("Holat fayli", STATE_FILE.name),
        ("AI kalitlar", f"{len(AI_KEYS)} ta"),
        ("Model", AI_MODEL),
        ("Limit", f"{MAX_RPM}/min, {MAX_RPH}/soat"),
        ("Debounce", f"{DEBOUNCE} s"),
        ("Faqat kontaktlar", "ha" if ONLY_CONTACTS else "yo'q"),
    ]

    print("=" * 62)
    print("  Telegram AI Userbot — konfiguratsiya tekshiruvi")
    print("=" * 62)
    for label, value in rows:
        print(f"  {label:<17}: {value}")
    print("-" * 62)
    print("  Modullar:")
    for path, purpose in MODULES:
        print(f"    {path:<24} — {purpose}")
    print("=" * 62)

    if not API_ID or not API_HASH:
        print("  ! API_ID / API_HASH ko'rsatilmagan — bot ishga tushmaydi.")
        return 1

    print("  Tuzilma tayyor. Ishga tushirish: python -m app.main")
    return 0


async def main() -> None:
    """Telegram'ga ulanadi va uzilishgacha ishlaydi."""
    if not API_ID or not API_HASH:
        raise SystemExit("API_ID / API_HASH .env faylda ko'rsatilmagan.")
    if not AI_KEYS:
        log.warning("AI_API_KEY yo'q — bot ishlaydi, lekin javob bera olmaydi.")

    memory.load_state()

    try:
        await client.start()
    except sqlite3.OperationalError as exc:
        raise SystemExit(
            f"Sessiya fayli boshqa jarayon tomonidan band ({exc}).\n"
            "Ehtimol bot allaqachon boshqa terminalda ishlayapti — uni to'xtating."
        ) from exc

    me = await client.get_me()
    memory.me_name = me.first_name or "Men"
    memory.system_prompt = ai.build_system_prompt(memory.me_name)

    log.info("─" * 62)
    log.info("Ulanish OK: %s (@%s) | model: %s", me.first_name, me.username, AI_MODEL)
    log.info("Kalitlar: %d | limit: %d/min, %d/soat | debounce %.1f s",
             len(AI_KEYS), MAX_RPM, MAX_RPH, DEBOUNCE)
    log.info("Global AI: %s | faqat kontaktlar: %s",
             "ON" if memory.ai_enabled else "OFF", "ha" if ONLY_CONTACTS else "yo'q")
    log.info("Buyruqlar: .ai on | .ai off | .ai on here | .ai off here | .ai status | .clear")
    log.info("─" * 62)

    asyncio.create_task(janitor())
    try:
        await client.run_until_disconnected()
    finally:
        memory.save_state()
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
