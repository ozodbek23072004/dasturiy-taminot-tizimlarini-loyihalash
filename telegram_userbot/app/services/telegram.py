"""Telegram bilan ishlash: mijoz, handlerlar va xabar yuborish.

Bu modul Telethon'ga bog'liq bo'lgan yagona joy. Qolgan modullar
(qoida bo'yicha) Telegram haqida hech narsa bilmaydi.
"""

from __future__ import annotations

import asyncio
import random
import time
from datetime import datetime, timezone

from telethon import TelegramClient, events
from telethon.errors import FloodWaitError, RPCError

from app.config import (
    API_HASH,
    API_ID,
    DEBOUNCE,
    HISTORY_TTL,
    IGNORED_IDS,
    MAX_INPUT_CHARS,
    MAX_MSG_AGE,
    MAX_RPH,
    MAX_RPM,
    ONLY_CONTACTS,
    REPLY_CHANCE,
    SESSION_PATH,
    TELEGRAM_SERVICE,
    TYPING_CPS_MAX,
    TYPING_CPS_MIN,
    AI_MODEL,
    log,
)
from app.core import limits, memory
from app.services import ai
from app.utils.text import split_reply

client = TelegramClient(str(SESSION_PATH), API_ID, API_HASH)


# ── Yuborish ─────────────────────────────────────────────────────────────────
async def human_typing(chat_id: int, text: str) -> None:
    """O'qish pauzasi + real yozish tezligidagi «yozmoqda...» holati."""
    await asyncio.sleep(random.uniform(0.3, 1.1))
    chars_per_second = random.uniform(TYPING_CPS_MIN, TYPING_CPS_MAX)
    duration = min(7.5, len(text) / chars_per_second + random.uniform(0.3, 1.0))
    async with client.action(chat_id, "typing"):
        await asyncio.sleep(duration)


async def send_with_flood_retry(chat_id: int, text: str, **kwargs) -> bool:
    """FloodWait bo'lsa kutib qayta yuboradi (3 martagacha)."""
    for attempt in range(3):
        try:
            await client.send_message(chat_id, text, **kwargs)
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


async def answer(chat_id: int, user_id: int, text: str, reply_to: int | None = None) -> None:
    """AI javobini olib, insondek bo'laklab yuboradi."""
    async with memory.locks[chat_id]:
        if limits.rate_limited():
            memory.stats["skipped"] += 1
            log.warning("Rate limit (daqiqada %s / soatda %s) — javob o'tkazib yuborildi",
                        MAX_RPM, MAX_RPH)
            return
        try:
            messages = [
                {"role": "system", "content": memory.system_prompt},
                *memory.history[user_id],
                {"role": "user", "content": text},
            ]
            reply = await ai.ask_ai(messages)
            if not reply:
                return

            parts = split_reply(reply)
            if not parts:
                return

            memory.remember(user_id, text, reply)

            try:                                    # o'qilgan deb belgilaymiz
                await client.send_read_acknowledge(chat_id)
            except RPCError:
                pass

            for index, part in enumerate(parts):
                await human_typing(chat_id, part)
                kwargs = {}
                if index == 0 and reply_to and random.random() < 0.25:
                    kwargs["reply_to"] = reply_to
                if await send_with_flood_retry(chat_id, part, **kwargs):
                    limits.record_reply()
                if index < len(parts) - 1:
                    await asyncio.sleep(random.uniform(0.4, 1.3))

            memory.stats["answered"] += 1
            log.info("Javob: %s → %d bo'lak, %d belgi", user_id, len(parts), len(reply))
        except Exception as exc:  # noqa: BLE001 — dastur to'xtab qolmasin
            memory.stats["errors"] += 1
            log.error("Javob xatosi: %s: %s", type(exc).__name__, exc)


# ── Handlerlar ───────────────────────────────────────────────────────────────
@client.on(events.NewMessage(incoming=True))
async def on_private(event: events.NewMessage.Event) -> None:
    """Kiruvchi shaxsiy xabar — faqat DM, faqat matn."""
    if not event.is_private:
        return

    sender = await event.get_sender()
    if sender is None or getattr(sender, "bot", False):
        return
    if event.sender_id in (TELEGRAM_SERVICE, *IGNORED_IDS):
        return
    if ONLY_CONTACTS and not getattr(sender, "contact", False):
        return

    text = (event.raw_text or "").strip()
    if not text:                                    # stiker, rasm, ovoz, bo'sh xabar
        return

    # bot qayta ishga tushganda eski xabarlarga javob bermaslik
    age = (datetime.now(timezone.utc) - event.date).total_seconds()
    if age > MAX_MSG_AGE:
        return

    if not memory.ai_active(event.chat_id):
        return
    if random.random() > REPLY_CHANCE:              # ixtiyoriy: ba'zilariga javob bermaslik
        return

    memory.stats["received"] += 1
    user_id = event.sender_id
    memory.last_msg[user_id] = event.id
    memory.pending[user_id].append(text[:MAX_INPUT_CHARS])

    # debounce: foydalanuvchi ketma-ket yozsa, hammasini bitta so'rovga jamlaymiz
    await asyncio.sleep(DEBOUNCE + random.uniform(0, 0.6))

    if memory.last_msg.get(user_id) != event.id:    # keyin yana xabar keldi
        return

    joined = "\n".join(memory.pending.pop(user_id, []))
    if not joined.strip():
        return
    await answer(event.chat_id, user_id, joined, reply_to=event.id)


@client.on(events.NewMessage(outgoing=True, pattern=r"^\.(ai|clear)\b\s*(.*)$"))
async def on_command(event: events.NewMessage.Event) -> None:
    """Egasi uchun boshqaruv buyruqlari: .ai on/off/status, .clear."""
    command = str(event.pattern_match.group(1))
    args = (event.pattern_match.group(2) or "").strip().lower().split()
    chat_id = event.chat_id

    try:
        await event.delete()                        # suhbatdosh buyruqni ko'rmasin
    except RPCError:
        pass

    if command == "clear":
        memory.forget(chat_id)
        log.info("Xotira tozalandi: %s", chat_id)
        return

    if not args:
        log.info("Buyruqlar: .ai on | off | on here | off here | status | .clear")
        return

    if args[0] == "status":
        uptime = int(time.time() - memory.started_at)
        log.info(
            "Holat: global=%s | bu chat=%s | model=%s | limit %s/min %s/soat | "
            "uptime %s min | qabul %s, javob %s, xato %s",
            "ON" if memory.ai_enabled else "OFF",
            "OFF" if chat_id in memory.chat_off else "ON",
            AI_MODEL, MAX_RPM, MAX_RPH, uptime // 60,
            memory.stats["received"], memory.stats["answered"], memory.stats["errors"],
        )
        return

    if args[0] not in {"on", "off"}:
        log.info("Noma'lum parametr: %s. Foydalanish: .ai on | off | on here | off here | status",
                 args[0])
        return

    enabled = args[0] == "on"
    if "here" in args:
        memory.toggle_chat(chat_id, enabled)
        log.info("Chat %s: AI %s", chat_id, "ON" if enabled else "OFF")
    else:
        memory.set_enabled(enabled)
        log.info("Global AI: %s", "ON" if enabled else "OFF")
    memory.save_state()


# ── Xizmat vazifasi ──────────────────────────────────────────────────────────
async def janitor() -> None:
    """Eski suhbatlarni tozalaydi — xotira cheksiz o'smasin."""
    while True:
        await asyncio.sleep(1800)
        removed = memory.cleanup_stale(HISTORY_TTL)
        if removed:
            log.info("Janitor: %d ta eski suhbat tozalandi", removed)
