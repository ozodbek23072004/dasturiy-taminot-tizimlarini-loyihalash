"""Loyiha konfiguratsiyasi.

Barcha sozlamalar `.env` faylidan o'qiladi. Kod ichida "sehrli raqamlar"
qoldirmaslik uchun har bir qiymat shu faylda bir marta aniqlanadi.
Boshqa modullar faqat shu yerdan import qiladi.
"""

from __future__ import annotations

import logging
import os
from logging.handlers import RotatingFileHandler
from pathlib import Path

from dotenv import load_dotenv

# ── Yo'llar ──────────────────────────────────────────────────────────────────
BASE_DIR = Path(__file__).resolve().parent.parent      # telegram_userbot/
load_dotenv(BASE_DIR / ".env")

SESSION_PATH = BASE_DIR / "userbot_session"
STATE_FILE = BASE_DIR / "state.json"
LOG_FILE = BASE_DIR / "bot.log"


# ── .env qiymatlarini xavfsiz o'qish ─────────────────────────────────────────
def env_int(key: str, default: int) -> int:
    try:
        return int(os.getenv(key, "") or default)
    except ValueError:
        return default


def env_float(key: str, default: float) -> float:
    try:
        return float(os.getenv(key, "") or default)
    except ValueError:
        return default


def env_bool(key: str, default: bool = False) -> bool:
    value = os.getenv(key, "").strip().lower()
    if not value:
        return default
    return value in {"1", "true", "yes", "on"}


# ── Telegram ─────────────────────────────────────────────────────────────────
API_ID = env_int("API_ID", 0)
API_HASH = os.getenv("API_HASH", "").strip()
TELEGRAM_SERVICE = 777000                    # Telegram tizim xabarlari
IGNORED_IDS = {
    int(x) for x in os.getenv("IGNORED_IDS", "").replace(" ", "").split(",") if x
}

# ── AI provayder ─────────────────────────────────────────────────────────────
AI_KEYS = [k.strip() for k in os.getenv("AI_API_KEY", "").split(",") if k.strip()]
AI_BASE_URL = os.getenv("AI_BASE_URL", "https://api.openai.com/v1").strip()
AI_MODEL = os.getenv("AI_MODEL", "gpt-4o-mini").strip()
AI_TIMEOUT = env_float("AI_TIMEOUT", 45.0)

# ── Xulq-atvor ───────────────────────────────────────────────────────────────
ONLY_CONTACTS = env_bool("ONLY_CONTACTS", False)
MAX_INPUT_CHARS = env_int("MAX_INPUT_CHARS", 1200)
HISTORY_SIZE = env_int("HISTORY_SIZE", 12)
HISTORY_TTL = env_int("HISTORY_TTL", 6 * 3600)      # 6 soat
MAX_MSG_AGE = env_int("MAX_MSG_AGE", 300)           # eski xabarlarga javob bermaymiz
TYPING_CPS_MIN = env_float("TYPING_CPS_MIN", 11.0)
TYPING_CPS_MAX = env_float("TYPING_CPS_MAX", 20.0)
MAX_RPM = env_int("MAX_RPM", 6)                     # daqiqada javob
MAX_RPH = env_int("MAX_RPH", 60)                    # soatda javob
REPLY_CHANCE = env_float("REPLY_CHANCE", 1.0)       # 1.0 = hammasiga javob
DEBOUNCE = env_float("DEBOUNCE", 1.5)
TZ_NAME = os.getenv("TZ_NAME", "Asia/Tashkent").strip()


# ── Logging: konsol + aylanuvchi fayl ────────────────────────────────────────
def setup_logging() -> logging.Logger:
    """Loggerni bir marta sozlaydi va qaytaradi."""
    logger = logging.getLogger("userbot")
    if logger.handlers:                     # ikki marta chaqirilsa takror qo'shmaymiz
        return logger

    logger.setLevel(logging.INFO)
    fmt = logging.Formatter(
        "%(asctime)s | %(levelname)-7s | %(message)s", "%Y-%m-%d %H:%M:%S"
    )

    console = logging.StreamHandler()
    console.setFormatter(fmt)
    logger.addHandler(console)

    try:
        rotating = RotatingFileHandler(
            LOG_FILE, maxBytes=2_000_000, backupCount=3, encoding="utf-8"
        )
        rotating.setFormatter(fmt)
        logger.addHandler(rotating)
    except OSError:
        pass                                # faylga yozib bo'lmasa — faqat konsol

    return logger


log = setup_logging()
