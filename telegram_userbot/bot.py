"""Telegram AI Userbot — faqat shaxsiy (DM) xabarlarga insondek javob beradi.

Ishga tushirish:  python bot.py

Tuzilma:
  1) Konfiguratsiya      — .env dan o'qiladi, ishga tushishda tekshiriladi
  2) AI qatlami          — kalitlar rotatsiyasi, sovutish, xato tasnifi
  3) Insonlashtirish     — javobni bo'laklash, yozish tezligi, pauzalar
  4) Holat               — xotira, chat_off, state.json
  5) Handlerlar          — kiruvchi DM, boshqaruv buyruqlari
  6) Xizmat vazifalari   — janitor (xotira tozalash), statistika
"""

import asyncio
import json
import logging
import os
import random
import re
import sqlite3
import time
from collections import defaultdict, deque
from datetime import datetime, timezone
from logging.handlers import RotatingFileHandler
from pathlib import Path

from dotenv import load_dotenv
from openai import (
    APIConnectionError,
    APIStatusError,
    APITimeoutError,
    AsyncOpenAI,
    AuthenticationError,
    BadRequestError,
    RateLimitError,
)
from telethon import TelegramClient, events
from telethon.errors import FloodWaitError, RPCError

# ── 1. Konfiguratsiya ────────────────────────────────────────────────────────
BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


def _env_float(key: str, default: float) -> float:
    try:
        return float(os.getenv(key, "") or default)
    except ValueError:
        return default


def _env_int(key: str, default: int) -> int:
    try:
        return int(os.getenv(key, "") or default)
    except ValueError:
        return default


API_ID = _env_int("API_ID", 0)
API_HASH = os.getenv("API_HASH", "").strip()
IGNORED_IDS = {int(x) for x in os.getenv("IGNORED_IDS", "").replace(" ", "").split(",") if x}
DEBOUNCE = _env_float("DEBOUNCE", 1.5)

AI_KEYS = [k.strip() for k in os.getenv("AI_API_KEY", "").split(",") if k.strip()]
AI_BASE_URL = os.getenv("AI_BASE_URL", "https://api.openai.com/v1").strip()
AI_MODEL = os.getenv("AI_MODEL", "gpt-4o-mini").strip()
AI_TIMEOUT = _env_float("AI_TIMEOUT", 45.0)

# Xulq-atvor
ONLY_CONTACTS = os.getenv("ONLY_CONTACTS", "0") in {"1", "true", "True", "yes"}
MAX_INPUT_CHARS = _env_int("MAX_INPUT_CHARS", 1200)
HISTORY_SIZE = _env_int("HISTORY_SIZE", 12)
HISTORY_TTL = _env_int("HISTORY_TTL", 6 * 3600)   # 6 soat
MAX_MSG_AGE = _env_int("MAX_MSG_AGE", 300)        # eski xabarlarga javob bermaymiz
TYPING_CPS_MIN = _env_float("TYPING_CPS_MIN", 11.0)
TYPING_CPS_MAX = _env_float("TYPING_CPS_MAX", 20.0)
MAX_RPM = _env_int("MAX_RPM", 6)                  # daqiqada javob
MAX_RPH = _env_int("MAX_RPH", 60)                 # soatda javob
REPLY_CHANCE = _env_float("REPLY_CHANCE", 1.0)    # 1.0 = hammasiga javob
TZ_NAME = os.getenv("TZ_NAME", "Asia/Tashkent").strip()

TELEGRAM_SERVICE = 777000  # Telegram tizim xabarlari
SESSION_PATH = BASE_DIR / "userbot_session"
STATE_FILE = BASE_DIR / "state.json"

# ── Logging (konsol + aylanuvchi fayl) ───────────────────────────────────────
log = logging.getLogger("userbot")
log.setLevel(logging.INFO)
_fmt = logging.Formatter("%(asctime)s | %(levelname)-7s | %(message)s", "%Y-%m-%d %H:%M:%S")

_console = logging.StreamHandler()
_console.setFormatter(_fmt)
log.addHandler(_console)

try:
    _file = RotatingFileHandler(BASE_DIR / "bot.log", maxBytes=2_000_000, backupCount=3, encoding="utf-8")
    _file.setFormatter(_fmt)
    log.addHandler(_file)
except OSError:
    pass  # faylga yozish imkoni bo'lmasa — faqat konsol

client = TelegramClient(str(SESSION_PATH), API_ID, API_HASH)

# ── 2. AI qatlami ────────────────────────────────────────────────────────────
_ai_clients = [AsyncOpenAI(api_key=k, base_url=AI_BASE_URL, timeout=AI_TIMEOUT) for k in AI_KEYS]
_ai_idx = 0
_ai_blocked_until: dict[int, float] = {}   # kalit -> shu vaqtgacha ishlatilmaydi
_PENALTIES_OK = True                       # provayder penalty parametrlarini qo'llab-quvvatlaydimi

# Qaysi xatolarda kalitni almashtirish kerak
_KEY_ERRORS = (AuthenticationError, RateLimitError)


async def _ai_request(messages: list[dict]) -> str:
    """Bitta so'rovni bajaradi (qayta urinishsiz)."""
    global _PENALTIES_OK
    kwargs: dict = {
        "model": AI_MODEL,
        "messages": messages,
        "temperature": 0.85,
        "max_tokens": 300,
    }
    if _PENALTIES_OK:
        kwargs["presence_penalty"] = 0.4
        kwargs["frequency_penalty"] = 0.4

    try:
        resp = await _ai_clients[_ai_idx].chat.completions.create(**kwargs)
    except BadRequestError:
        # Ba'zi provayderlar (Gemini) penalty parametrlarini qo'llab-quvvatlamaydi
        if not _PENALTIES_OK:
            raise
        _PENALTIES_OK = False
        log.info("Provayder penalty parametrlarini qabul qilmadi — o'chirib qayta so'raymiz")
        kwargs.pop("presence_penalty", None)
        kwargs.pop("frequency_penalty", None)
        resp = await _ai_clients[_ai_idx].chat.completions.create(**kwargs)
    return (resp.choices[0].message.content or "").strip()


async def ask_ai(messages: list[dict]) -> str:
    """AI javobi. Kvota/avtorizatsiya xatosida keyingi kalitga, tarmoq xatosida qayta urinadi."""
    global _ai_idx
    if not _ai_clients:
        raise RuntimeError("AI_API_KEY ko'rsatilmagan.")

    n = len(_ai_clients)
    last_err: Exception | None = None

    for attempt in range(n * 2):
        now = time.monotonic()
        # sovutilgan kalitlarni chetlab o'tamiz
        candidates = [i for i in range(n) if _ai_blocked_until.get(i, 0) <= now]
        if not candidates:
            wait = min(_ai_blocked_until.values()) - now
            log.warning("Barcha AI kalitlar sovutishda, %.0f s kutamiz", max(wait, 1))
            await asyncio.sleep(max(wait, 1))
            continue

        if _ai_idx not in candidates:
            _ai_idx = candidates[0]

        try:
            return await _ai_request(messages)
        except (APITimeoutError, APIConnectionError) as e:
            last_err = e
            log.warning("AI tarmoq xatosi (%s) — %.1f s dan keyin qayta", type(e).__name__,
                        min(0.8 * (attempt + 1), 4))
            await asyncio.sleep(min(0.8 * (attempt + 1), 4))
        except _KEY_ERRORS as e:
            last_err = e
            # 429 bo'lsa kalitni 60 s sovutamiz, 401/403 bo'lsa 1 soat
            cool = 60 if isinstance(e, RateLimitError) else 3600
            _ai_blocked_until[_ai_idx] = time.monotonic() + cool
            log.warning("AI kalit #%s ishlamadi (%s) — %s s sovutish", _ai_idx + 1,
                        type(e).__name__, cool)
            _ai_idx = (_ai_idx + 1) % n
        except APIStatusError as e:
            last_err = e
            if e.status_code in (401, 402, 403, 429, 503):
                _ai_blocked_until[_ai_idx] = time.monotonic() + (60 if e.status_code == 429 else 1800)
                log.warning("AI kalit #%s: HTTP %s — keyingi kalit", _ai_idx + 1, e.status_code)
                _ai_idx = (_ai_idx + 1) % n
            else:
                log.warning("AI HTTP %s — qayta urinamiz", e.status_code)
                await asyncio.sleep(1.5)
        except Exception as e:  # noqa: BLE001 — dastur to'xtab qolmasin
            last_err = e
            log.error("AI kutilmagan xato: %s", e)
            break

    raise last_err if last_err else RuntimeError("AI javob bermadi.")


# ── 3. Insonlashtirish ───────────────────────────────────────────────────────
_SENT_RE = re.compile(r"(?<=[.!?…])\s+|\n+")


def strip_formatting(text: str) -> str:
    """AI'ga xos markdown belgilarini olib tashlaydi — odam bunday yozmaydi."""
    text = re.sub(r"\*\*(.+?)\*\*", r"\1", text)
    text = re.sub(r"(?<!\w)__(.+?)__(?!\w)", r"\1", text)
    text = re.sub(r"`([^`]+)`", r"\1", text)
    text = re.sub(r"^#{1,6}\s*", "", text, flags=re.M)
    text = re.sub(r"^\s*[-*•]\s+", "", text, flags=re.M)
    text = re.sub(r"^\s*\d+[.)]\s+", "", text, flags=re.M)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def split_reply(text: str, max_parts: int = 3, soft_limit: int = 160) -> list[str]:
    """Uzun javobni insondek 1-3 ta qisqa xabarga bo'ladi."""
    text = strip_formatting(text)
    if not text:
        return []
    if len(text) <= 90 and "\n" not in text:
        return [text]

    pieces = [p.strip() for p in _SENT_RE.split(text) if p.strip()]
    chunks: list[str] = []
    cur = ""
    for p in pieces:
        cand = f"{cur} {p}".strip() if cur else p
        if len(cand) <= soft_limit:
            cur = cand
        else:
            if cur:
                chunks.append(cur)
            cur = p
    if cur:
        chunks.append(cur)

    if len(chunks) > max_parts:  # qolganini bitta xabarga jamlaymiz
        chunks = chunks[: max_parts - 1] + [" ".join(chunks[max_parts - 1:])]
    return chunks[:max_parts]


async def human_typing(chat_id: int, text: str) -> None:
    """O'qish pauzasi + real yozish tezligidagi 'yozmoqda...' holati."""
    await asyncio.sleep(random.uniform(0.3, 1.1))          # xabarni o'qish/think
    cps = random.uniform(TYPING_CPS_MIN, TYPING_CPS_MAX)    # belgi/sekund
    dur = min(7.5, len(text) / cps + random.uniform(0.3, 1.0))
    async with client.action(chat_id, "typing"):
        await asyncio.sleep(dur)


# ── 4. Holat ─────────────────────────────────────────────────────────────────
history: dict[int, deque] = defaultdict(lambda: deque(maxlen=HISTORY_SIZE))
pending: dict[int, list[str]] = defaultdict(list)   # debounce paytida yig'ilgan matnlar
last_msg: dict[int, int] = {}
last_activity: dict[int, float] = {}
locks: dict[int, asyncio.Lock] = defaultdict(asyncio.Lock)
chat_off: set[int] = set()
_reply_times: deque[float] = deque(maxlen=1000)

AI_ENABLED = True
system_prompt = ""
me_name = ""
started_at = time.time()
stats = {"received": 0, "answered": 0, "skipped": 0, "errors": 0}


def ai_active(chat_id: int) -> bool:
    return AI_ENABLED and chat_id not in chat_off


def rate_limited() -> bool:
    """Anti-ban: daqiqa/soat limiti."""
    now = time.monotonic()
    while _reply_times and now - _reply_times[0] > 3600:
        _reply_times.popleft()
    per_min = sum(1 for t in _reply_times if now - t <= 60)
    return per_min >= MAX_RPM or len(_reply_times) >= MAX_RPH


def load_state() -> None:
    global AI_ENABLED
    try:
        data = json.loads(STATE_FILE.read_text(encoding="utf-8"))
        AI_ENABLED = bool(data.get("ai_enabled", True))
        chat_off.update(int(x) for x in data.get("chat_off", []))
        log.info("Holat yuklandi: global=%s, off-chatlar=%s", AI_ENABLED, len(chat_off))
    except (OSError, ValueError):
        pass


def save_state() -> None:
    try:
        STATE_FILE.write_text(
            json.dumps({"ai_enabled": AI_ENABLED, "chat_off": sorted(chat_off)}, ensure_ascii=False),
            encoding="utf-8",
        )
    except OSError as e:
        log.warning("Holatni saqlash imkoni yo'q: %s", e)


def build_system_prompt(name: str) -> str:
    try:
        from zoneinfo import ZoneInfo

        now = datetime.now(ZoneInfo(TZ_NAME))
        clock = f"{now:%H:%M}, {now:%A}"
    except Exception:  # noqa: BLE001
        clock = datetime.now().strftime("%H:%M")

    return (
        f"Sen {name}san — Telegram'dagi oddiy odam, do'stlaring va tanishlaring bilan "
        f"shu akkauntdan yozishyapsan. Hozirgi vaqt: {clock}.\n\n"
        "Uslub qoidalari (qat'iy amal qil):\n"
        "- Qisqa yoz. Ko'p hollarda 1 gap, ba'zan 2-3 qisqa gap. Katta paragraf yozma.\n"
        "- Robotga o'xshash shablonlardan qoch: 'Assalomu alaykum, qanday yordam bera olaman?' "
        "kabi jumlalar YOZMA.\n"
        "- Har safar salomlashma. Suhbat o'rtasida bo'lsang — to'g'ridan-to'g'ri gapga o't.\n"
        "- Har javobda savol berish shart emas. Ba'zan qisqa 'ha', 'xo'p', 'mayli', 'ok' yetarli.\n"
        "- Markdown ishlatma: **qalin**, ro'yxat, sarlavha, `kod` — hech qanday. Faqat oddiy matn.\n"
        "- Emoji juda kam, o'rinli bo'lsa bittagina.\n"
        "- Suhbatdosh qaysi tilda yozsa, o'sha tilda javob ber. O'zbekcha bo'lsa — jonli, "
        "so'zlashuv tilida, 'sen' deb.\n"
        "- Bilmasang — to'qib chiqarma. 'Bilmayman' deb ayt yoki mavzuni o'zgartir.\n"
        "- O'zingni sun'iy intellekt yoki bot deb tanishtirma.\n"
        "- Takrorlanma: oldingi javoblaringdagi iboralarni qayta ishlatma."
    )


# ── 5. Javob berish ──────────────────────────────────────────────────────────
async def answer(chat_id: int, user_id: int, text: str, reply_to: int | None = None) -> None:
    """AI javobini olib, insondek bo'laklab yuboradi."""
    async with locks[chat_id]:
        if rate_limited():
            stats["skipped"] += 1
            log.warning("Rate limit (daqiqada %s / soatda %s) — javob o'tkazib yuborildi", MAX_RPM, MAX_RPH)
            return
        try:
            messages = [
                {"role": "system", "content": system_prompt},
                *history[user_id],
                {"role": "user", "content": text},
            ]
            reply = await ask_ai(messages)
            if not reply:
                return

            parts = split_reply(reply)
            if not parts:
                return

            history[user_id].append({"role": "user", "content": text})
            history[user_id].append({"role": "assistant", "content": reply})
            last_activity[user_id] = time.time()

            # o'qilgan deb belgilaymiz — odam xabarni ko'radi
            try:
                await client.send_read_acknowledge(chat_id)
            except RPCError:
                pass

            for i, part in enumerate(parts):
                await human_typing(chat_id, part)
                kwargs = {}
                if i == 0 and reply_to and random.random() < 0.25:
                    kwargs["reply_to"] = reply_to   # ba'zan javob sifatida
                sent = await _send_with_flood_retry(chat_id, part, **kwargs)
                if sent:
                    _reply_times.append(time.monotonic())
                if i < len(parts) - 1:
                    await asyncio.sleep(random.uniform(0.4, 1.3))

            stats["answered"] += 1
            log.info("Javob: %s → %d bo'lak, %d belgi", user_id, len(parts), len(reply))
        except Exception as e:  # noqa: BLE001 — dastur to'xtab qolmasin
            stats["errors"] += 1
            log.error("Javob xatosi: %s: %s", type(e).__name__, e)


async def _send_with_flood_retry(chat_id: int, text: str, **kwargs) -> bool:
    for attempt in range(3):
        try:
            await client.send_message(chat_id, text, **kwargs)
            return True
        except FloodWaitError as e:
            wait = e.seconds + 2
            log.warning("FloodWait: %s s kutamiz", e.seconds)
            if attempt == 2:
                return False
            await asyncio.sleep(min(wait, 120))
        except RPCError as e:
            log.error("Yuborishda RPC xatosi: %s", e)
            return False
    return False


# ── Handlerlar ───────────────────────────────────────────────────────────────
@client.on(events.NewMessage(incoming=True))
async def on_private(event: events.NewMessage.Event) -> None:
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
    if not text:                       # stiker, rasm, ovoz, bo'sh xabar
        return

    # bot qayta ishga tushganda eski xabarlarga javob bermaslik
    age = (datetime.now(timezone.utc) - event.date).total_seconds()
    if age > MAX_MSG_AGE:
        return

    if not ai_active(event.chat_id):
        return
    if random.random() > REPLY_CHANCE:  # ixtiyoriy: ba'zilariga javob bermaslik
        return

    stats["received"] += 1
    uid = event.sender_id
    last_msg[uid] = event.id
    pending[uid].append(text[:MAX_INPUT_CHARS])

    await asyncio.sleep(DEBOUNCE + random.uniform(0, 0.6))

    if last_msg.get(uid) != event.id:    # undan keyin yana xabar keldi — u javob beradi
        return

    joined = "\n".join(pending.pop(uid, []))
    if not joined.strip():
        return
    await answer(event.chat_id, uid, joined, reply_to=event.id)


@client.on(events.NewMessage(outgoing=True, pattern=r"^\.(ai|clear)\b\s*(.*)$"))
async def on_command(event: events.NewMessage.Event) -> None:
    global AI_ENABLED
    cmd = str(event.pattern_match.group(1))
    args = (event.pattern_match.group(2) or "").strip().lower().split()
    chat_id = event.chat_id

    try:
        await event.delete()             # suhbatdosh buyruqni ko'rmasin
    except RPCError:
        pass

    if cmd == "clear":
        history.pop(chat_id, None)
        pending.pop(chat_id, None)
        log.info("Xotira tozalandi: %s", chat_id)
        return

    if not args:
        log.info("Buyruqlar: .ai on | off | on here | off here | status | .clear")
        return

    if args[0] == "status":
        uptime = int(time.time() - started_at)
        log.info(
            "Holat: global=%s | bu chat=%s | model=%s | limit %s/min %s/soat | "
            "uptime %s min | qabul %s, javob %s, xato %s",
            "ON" if AI_ENABLED else "OFF",
            "OFF" if chat_id in chat_off else "ON",
            AI_MODEL, MAX_RPM, MAX_RPH, uptime // 60,
            stats["received"], stats["answered"], stats["errors"],
        )
        return

    if args[0] not in {"on", "off"}:
        log.info("Noma'lum parametr: %s. Foydalanish: .ai on | off | on here | off here | status",
                 args[0])
        return

    state = args[0] == "on"
    if "here" in args:
        if state:
            chat_off.discard(chat_id)
        else:
            chat_off.add(chat_id)
        log.info("Chat %s: AI %s", chat_id, "ON" if state else "OFF")
    else:
        AI_ENABLED = state
        log.info("Global AI: %s", "ON" if state else "OFF")
    save_state()


# ── 6. Xizmat vazifalari ─────────────────────────────────────────────────────
async def janitor() -> None:
    """Eski foydalanuvchi ma'lumotlarini tozalaydi (xotira o'sib ketmasin)."""
    while True:
        await asyncio.sleep(1800)
        now = time.time()
        stale = [u for u, t in last_activity.items() if now - t > HISTORY_TTL]
        for u in stale:
            history.pop(u, None)
            last_activity.pop(u, None)
            last_msg.pop(u, None)
            pending.pop(u, None)
        if stale:
            log.info("Janitor: %d ta eski suhbat tozalandi", len(stale))


async def main() -> None:
    global system_prompt, me_name

    if not API_ID or not API_HASH:
        raise SystemExit("API_ID / API_HASH .env faylda ko'rsatilmagan.")
    if not AI_KEYS:
        log.warning("AI_API_KEY yo'q — bot ishlaydi, lekin javob bera olmaydi.")

    load_state()

    try:
        await client.start()
    except sqlite3.OperationalError as e:
        raise SystemExit(
            f"Sessiya fayli boshqa jarayon tomonidan band ({e}).\n"
            "Ehtimol bot allaqachon boshqa terminalda ishlayapti — uni to'xtating."
        ) from e

    me = await client.get_me()
    me_name = me.first_name or "Men"
    system_prompt = build_system_prompt(me_name)

    log.info("─" * 62)
    log.info("Ulanish OK: %s (@%s) | model: %s", me.first_name, me.username, AI_MODEL)
    log.info("Kalitlar: %d | limit: %d/min, %d/soat | debounce %.1f s",
             len(AI_KEYS), MAX_RPM, MAX_RPH, DEBOUNCE)
    log.info("Global AI: %s | faqat kontaktlar: %s", "ON" if AI_ENABLED else "OFF",
             "ha" if ONLY_CONTACTS else "yo'q")
    log.info("Buyruqlar: .ai on | .ai off | .ai on here | .ai off here | .ai status | .clear")
    log.info("─" * 62)

    asyncio.create_task(janitor())
    try:
        await client.run_until_disconnected()
    finally:
        save_state()
        await client.disconnect()
        log.info("To'xtatildi.")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        log.info("To'xtatildi (Ctrl+C).")
