"""Loyiha konfiguratsiyasi — Singleton andozasi.

`.env` bir marta o'qiladi va o'zgarmas `Settings` obyektiga yig'iladi.
`get_settings()` keshlangan: dastur davomida bitta nusxa ishlatiladi.
Testda esa `Settings(...)` ni qo'lda yasab berish mumkin — shu sababli
global holatga bog'lanib qolmaymiz.

Faqat shu fayl `os.environ` ni o'qiydi; qolgan modullar qiymatlarni
`Settings` dan oladi.
"""

from __future__ import annotations

import logging
import os
from dataclasses import dataclass
from functools import lru_cache
from logging.handlers import RotatingFileHandler
from pathlib import Path

from dotenv import load_dotenv

# ── Yo'llar ──────────────────────────────────────────────────────────────────
BASE_DIR = Path(__file__).resolve().parent.parent      # telegram_userbot/
load_dotenv(BASE_DIR / ".env")

# Konteynerda ma'lumotlar alohida jildda turadi: DATA_DIR=/data.
# Hostda esa hamma narsa loyiha papkasida qoladi.
DATA_DIR = Path(os.getenv("DATA_DIR", "") or BASE_DIR)

SESSION_PATH = DATA_DIR / "userbot_session"
STATE_FILE = DATA_DIR / "state.json"
HISTORY_FILE = DATA_DIR / "history.json"
DB_FILE = DATA_DIR / "userbot.db"
LOG_FILE = DATA_DIR / "bot.log"


# ── .env qiymatlarini xavfsiz o'qish ─────────────────────────────────────────
def env_int(key: str, default: int) -> int:
    """Butun sonli qiymatni o'qiydi; xato bo'lsa — `default`."""
    try:
        return int(os.getenv(key, "") or default)
    except ValueError:
        return default


def env_float(key: str, default: float) -> float:
    """Haqiqiy sonli qiymatni o'qiydi; xato bo'lsa — `default`."""
    try:
        return float(os.getenv(key, "") or default)
    except ValueError:
        return default


def env_bool(key: str, default: bool = False) -> bool:
    """Mantiqiy qiymatni o'qiydi (`1/true/yes/on`)."""
    value = os.getenv(key, "").strip().lower()
    if not value:
        return default
    return value in {"1", "true", "yes", "on"}


def env_list(key: str) -> tuple[str, ...]:
    """Vergul bilan ajratilgan ro'yxatni o'qiydi."""
    return tuple(x.strip() for x in os.getenv(key, "").split(",") if x.strip())


def env_pairs(key: str) -> tuple[tuple[str, str], ...]:
    """`nom:qiymat` juftlarini vergul bilan ajratib o'qiydi (masalan API kalitlari)."""
    pairs = []
    for item in env_list(key):
        name, sep, value = item.partition(":")
        if sep and name.strip() and value.strip():
            pairs.append((name.strip(), value.strip()))
    return tuple(pairs)


# ── Sozlamalar ───────────────────────────────────────────────────────────────
@dataclass(frozen=True)
class Settings:
    """Dasturning barcha sozlamalari — bitta o'zgarmas obyektda."""

    # Telegram
    api_id: int = 0
    api_hash: str = ""
    telegram_service: int = 777000
    ignored_ids: frozenset[int] = frozenset()

    # AI provayder
    ai_provider: str = "openai"                 # "openai" yoki "demo"
    ai_keys: tuple[str, ...] = ()
    ai_base_url: str = "https://api.openai.com/v1"
    ai_model: str = "gpt-4o-mini"
    ai_models: tuple[str, ...] = ()
    ai_timeout: float = 45.0
    tavily_key: str = ""

    # Xulq-atvor
    only_contacts: bool = False
    max_input_chars: int = 1200
    history_size: int = 12
    history_ttl: int = 6 * 3600
    history_backend: str = "memory"             # memory | json | sqlite
    max_msg_age: int = 300
    typing_cps_min: float = 11.0
    typing_cps_max: float = 20.0
    max_rpm: int = 6
    max_rph: int = 60
    reply_chance: float = 1.0
    debounce: float = 1.5
    tz_name: str = "Asia/Tashkent"

    # Javobni bo'laklash andozasi: "whole", "smart" yoki "paragraph"
    split_strategy: str = "smart"
    reply_max_parts: int = 3
    reply_soft_limit: int = 160

    # Javob yetkazish pauzalari (API va testlarda 0 bo'lishi mumkin)
    deliver_gap_min: float = 0.4
    deliver_gap_max: float = 1.3
    reply_to_chance: float = 0.25

    # REST API
    api_host: str = "127.0.0.1"
    api_port: int = 8000

    # API kalitlari: (kalit, rol) juftlari. Bo'sh bo'lsa himoya o'chiq.
    api_keys: tuple[tuple[str, str], ...] = ()

    @classmethod
    def from_env(cls) -> "Settings":
        """`.env` dagi qiymatlardan sozlamalar yasaydi."""
        return cls(
            api_id=env_int("API_ID", 0),
            api_hash=os.getenv("API_HASH", "").strip(),
            telegram_service=env_int("TELEGRAM_SERVICE", 777000),
            ignored_ids=frozenset(
                int(x) for x in env_list("IGNORED_IDS") if x.lstrip("-").isdigit()
            ),
            ai_provider=os.getenv("AI_PROVIDER", "openai").strip().lower(),
            ai_keys=env_list("AI_API_KEY"),
            ai_base_url=os.getenv("AI_BASE_URL", "https://api.openai.com/v1").strip(),
            ai_model=os.getenv("AI_MODEL", "gpt-4o-mini").strip(),
            ai_models=env_list("AI_MODELS"),
            ai_timeout=env_float("AI_TIMEOUT", 45.0),
            tavily_key=os.getenv("TAVILY_API_KEY", "").strip(),
            only_contacts=env_bool("ONLY_CONTACTS", False),
            max_input_chars=env_int("MAX_INPUT_CHARS", 1200),
            history_size=env_int("HISTORY_SIZE", 12),
            history_ttl=env_int("HISTORY_TTL", 6 * 3600),
            history_backend=os.getenv("HISTORY_BACKEND", "memory").strip().lower(),
            max_msg_age=env_int("MAX_MSG_AGE", 300),
            typing_cps_min=env_float("TYPING_CPS_MIN", 11.0),
            typing_cps_max=env_float("TYPING_CPS_MAX", 20.0),
            max_rpm=env_int("MAX_RPM", 6),
            max_rph=env_int("MAX_RPH", 60),
            reply_chance=env_float("REPLY_CHANCE", 1.0),
            debounce=env_float("DEBOUNCE", 1.5),
            tz_name=os.getenv("TZ_NAME", "Asia/Tashkent").strip(),
            split_strategy=os.getenv("SPLIT_STRATEGY", "smart").strip().lower(),
            reply_max_parts=env_int("REPLY_MAX_PARTS", 3),
            reply_soft_limit=env_int("REPLY_SOFT_LIMIT", 160),
            deliver_gap_min=env_float("DELIVER_GAP_MIN", 0.4),
            deliver_gap_max=env_float("DELIVER_GAP_MAX", 1.3),
            reply_to_chance=env_float("REPLY_TO_CHANCE", 0.25),
            api_host=os.getenv("API_HOST", "127.0.0.1").strip(),
            api_port=env_int("API_PORT", 8000),
            api_keys=env_pairs("API_KEYS"),
        )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Sozlamalarning yagona nusxasi (Singleton).

    `lru_cache` tufayli `.env` faqat birinchi chaqiruvda o'qiladi.
    """
    return Settings.from_env()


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
    if os.getenv("LOG_FORMAT", "text").strip().lower() == "json":
        from app.monitoring.logging import JsonFormatter

        fmt = JsonFormatter()               # LOG_FORMAT=json — mashina o'qishi uchun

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
