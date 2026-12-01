"""Composition root — barcha qismlarni bir joyda yig'adi.

Faqat shu fayl `config` ni ham, adapterlarni ham, use case'larni ham
biladi. Qolgan modullar bir-birini bilvosita — portlar orqali ko'radi.
Shuning uchun testda `Container` o'rniga soxta obyektlar berish kifoya.
"""

from __future__ import annotations

import asyncio
import time
from collections import defaultdict

from app.adapters import JsonStateStore, MemoryHistory, OpenAIProvider, TelethonSender
from app.adapters.openai_provider import build_system_prompt
from app.config import (
    AI_BASE_URL,
    AI_KEYS,
    AI_MODEL,
    AI_TIMEOUT,
    HISTORY_SIZE,
    HISTORY_TTL,
    IGNORED_IDS,
    MAX_MSG_AGE,
    MAX_RPH,
    MAX_RPM,
    ONLY_CONTACTS,
    REPLY_CHANCE,
    STATE_FILE,
    TELEGRAM_SERVICE,
    TYPING_CPS_MAX,
    TYPING_CPS_MIN,
    TZ_NAME,
)
from app.domain.messages import BotState
from app.domain.rate_limit import RateLimiter
from app.usecases import DeliverReply, GenerateReply, ReplyPolicy, ShouldReply


class Container:
    """Tizimning barcha obyektlari va ularning bog'lanishlari."""

    def __init__(self, client=None) -> None:
        # ── adapterlar ──────────────────────────────────────────────────────
        self.state_store = JsonStateStore(STATE_FILE)
        self.history = MemoryHistory(HISTORY_SIZE)
        self.limiter = RateLimiter(MAX_RPM, MAX_RPH)
        self.ai = OpenAIProvider(AI_KEYS, AI_MODEL, AI_BASE_URL, AI_TIMEOUT)
        self.sender = TelethonSender(client) if client is not None else None

        # ── holat ───────────────────────────────────────────────────────────
        self.state: BotState = self.state_store.load()
        self.started_at = time.time()
        self.stats = {"received": 0, "answered": 0, "skipped": 0, "errors": 0}
        self.locks: dict[int, asyncio.Lock] = defaultdict(asyncio.Lock)

        # ── use case'lar ────────────────────────────────────────────────────
        self.should_reply = ShouldReply(
            ReplyPolicy(
                only_contacts=ONLY_CONTACTS,
                max_age_seconds=MAX_MSG_AGE,
                reply_chance=REPLY_CHANCE,
                ignored_ids=frozenset(IGNORED_IDS | {TELEGRAM_SERVICE}),
            )
        )
        self.generate = GenerateReply(
            ai=self.ai,
            history=self.history,
            system_prompt="",
            cps_min=TYPING_CPS_MIN,
            cps_max=TYPING_CPS_MAX,
        )
        self.deliver = DeliverReply(
            sender=self.sender,
            history=self.history,
            limiter=self.limiter,
        )

        self.history_ttl = HISTORY_TTL

    def bind_user(self, name: str) -> None:
        """Bot egasining ismi ma'lum bo'lgach tizim ko'rsatmasini tayyorlaydi."""
        self.generate.system_prompt = build_system_prompt(name, TZ_NAME)

    def save_state(self) -> None:
        self.state_store.save(self.state)
