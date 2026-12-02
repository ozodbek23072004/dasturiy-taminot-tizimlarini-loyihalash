"""Obyekt yasash — Factory andozasi.

Qaysi bajarilish kerakligini `Settings` aytadi, `build_*` funksiyalari esa
obyektni yasab qaytaradi. Yangi provayder yoki saqlash usuli qo'shish uchun
faqat registrga bitta yozuv qo'shiladi — qolgan kod o'zgarmaydi.

    settings.ai_provider = "demo"   → DemoAI
    settings.ai_provider = "openai" → OpenAIProvider

`container.py` faqat shu yerdagi funksiyalarni chaqiradi, shuning uchun
bog'liqliklar bitta joyda yig'iladi.
"""

from __future__ import annotations

from pathlib import Path
from typing import Callable

from app.adapters.demo_ai import DemoAI
from app.adapters.json_history import JsonHistory
from app.adapters.json_state import JsonStateStore
from app.adapters.memory_history import MemoryHistory
from app.adapters.openai_provider import OpenAIProvider
from app.adapters.sqlite_history import SqliteHistory
from app.adapters.telethon_sender import TelethonSender
from app.config import DB_FILE, HISTORY_FILE, STATE_FILE, Settings
from app.domain.rate_limit import RateLimiter
from app.domain.splitting import ParagraphSplit, SmartSplit, SplitStrategy, WholeReply
from app.ports import AIProvider, HistoryStore, MessageSender, StateStore

# ── registrlar ───────────────────────────────────────────────────────────────
AI_FACTORIES: dict[str, Callable[[Settings], AIProvider]] = {
    "openai": lambda s: OpenAIProvider(
        list(s.ai_keys), s.ai_model, s.ai_base_url, s.ai_timeout
    ),
    "demo": lambda s: DemoAI(),
}

HISTORY_FACTORIES: dict[str, Callable[[Settings], HistoryStore]] = {
    "memory": lambda s: MemoryHistory(s.history_size),
    "json": lambda s: JsonHistory(HISTORY_FILE, s.history_size),
    "sqlite": lambda s: SqliteHistory(DB_FILE, s.history_size),
}

SPLIT_FACTORIES: dict[str, Callable[[Settings], SplitStrategy]] = {
    "whole": lambda s: WholeReply(),
    "smart": lambda s: SmartSplit(s.reply_max_parts, s.reply_soft_limit),
    "paragraph": lambda s: ParagraphSplit(s.reply_max_parts + 1, s.reply_soft_limit),
}


def _pick(name: str, registry: dict, kind: str):
    try:
        return registry[name]
    except KeyError:
        known = ", ".join(sorted(registry))
        raise ValueError(f"noma'lum {kind}: {name!r} (mavjudlari: {known})") from None


def create_ai(name: str, settings: Settings) -> AIProvider:
    """Nomi bo'yicha AI provayderini yasaydi."""
    return _pick(name, AI_FACTORIES, "AI provayder")(settings)


def build_ai(settings: Settings) -> AIProvider:
    """Sozlamaga mos AI provayderini yasaydi."""
    return create_ai(settings.ai_provider, settings)


def build_history(settings: Settings) -> HistoryStore:
    """Sozlamaga mos tarix saqlash usulini yasaydi."""
    return _pick(settings.history_backend, HISTORY_FACTORIES, "tarix backend")(settings)


def build_splitter(settings: Settings) -> SplitStrategy:
    """Sozlamaga mos bo'laklash andozasini yasaydi."""
    return _pick(settings.split_strategy, SPLIT_FACTORIES, "bo'laklash usuli")(settings)


def build_state_store(settings: Settings, path: Path | str | None = None) -> StateStore:
    """Holat saqlash joyini yasaydi (path berilmasa — STATE_FILE)."""
    return JsonStateStore(path or STATE_FILE)


def build_limiter(settings: Settings) -> RateLimiter:
    """Sozlamadagi limitlar bilan `RateLimiter` yasaydi."""
    return RateLimiter(settings.max_rpm, settings.max_rph)


def build_sender(client=None) -> MessageSender | None:
    """Mijoz berilsa — `TelethonSender`, aks holda `None`."""
    return TelethonSender(client) if client is not None else None
