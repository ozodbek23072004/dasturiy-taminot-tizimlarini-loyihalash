"""Composition root — barcha qismlarni bir joyda yig'adi.

Bog'liqliklar tashqaridan uzatiladi (Dependency Injection): `Container`
o'zi faqat `Settings` ni oladi, obyektlarni esa `factories` yasaydi.
Shu tufayli testda `Container(settings=Settings(ai_provider="demo"))`
deb yozish kifoya — `.env` ham, tarmoq ham kerak emas.

Qolgan modullar bir-birini portlar orqali ko'radi, shuning uchun ular
`Container` haqida ham bilmaydi.
"""

from __future__ import annotations

import asyncio
import time
from collections import defaultdict

from app.adapters.openai_provider import build_system_prompt
from app.config import Settings, get_settings, log
from app.domain.events import Event
from app.domain.messages import BotState
from app.events import AsyncEventBus, LogListener, StatsListener
from app.factories import (
    build_ai,
    build_history,
    build_limiter,
    build_sender,
    build_splitter,
    build_state_store,
)
from app.ports import MessageSender
from app.usecases import DeliverReply, GenerateReply, ReplyPolicy, ShouldReply


class Container:
    """Tizimning barcha obyektlari va ularning bog'lanishlari."""

    def __init__(
        self,
        client=None,
        settings: Settings | None = None,
        sender: MessageSender | None = None,
    ) -> None:
        self.settings = settings or get_settings()

        # ── adapterlar: qaysi bajarilish kerakligini sozlama aytadi ──────────
        self.state_store = build_state_store(self.settings)
        self.history = build_history(self.settings)
        self.limiter = build_limiter(self.settings)
        self.ai = build_ai(self.settings)
        self.sender = sender if sender is not None else build_sender(client)
        self.splitter = build_splitter(self.settings)

        # ── hodisalar shinasi: ishlovchilar shu yerda ro'yxatga olinadi ──────
        self.events = AsyncEventBus()
        self.event_log = LogListener()
        self.event_stats = StatsListener()
        self.events.subscribe(Event, self.event_log)
        self.events.subscribe(Event, self.event_stats)

        # ── holat ───────────────────────────────────────────────────────────
        self.state: BotState = self.state_store.load()
        self.started_at = time.time()
        self.stats = {"received": 0, "answered": 0, "skipped": 0, "errors": 0}
        self.locks: dict[int, asyncio.Lock] = defaultdict(asyncio.Lock)

        # ── use case'lar: bog'liqliklar konstruktor orqali beriladi ─────────
        self.should_reply = ShouldReply(
            ReplyPolicy(
                only_contacts=self.settings.only_contacts,
                max_age_seconds=self.settings.max_msg_age,
                reply_chance=self.settings.reply_chance,
                ignored_ids=frozenset(
                    self.settings.ignored_ids | {self.settings.telegram_service}
                ),
            )
        )
        self.generate = GenerateReply(
            ai=self.ai,
            history=self.history,
            system_prompt="",
            splitter=self.splitter,
            cps_min=self.settings.typing_cps_min,
            cps_max=self.settings.typing_cps_max,
            bus=self.events,
        )
        self.deliver = DeliverReply(
            sender=self.sender,
            history=self.history,
            limiter=self.limiter,
            gap_min=self.settings.deliver_gap_min,
            gap_max=self.settings.deliver_gap_max,
            reply_to_chance=self.settings.reply_to_chance,
            bus=self.events,
        )

        self.history_ttl = self.settings.history_ttl
        log.debug(
            "Yig'ildi: AI=%s, tarix=%s, bo'laklash=%s",
            type(self.ai).__name__,
            type(self.history).__name__,
            type(self.splitter).__name__,
        )

    def bind_user(self, name: str) -> None:
        """Bot egasining ismi ma'lum bo'lgach tizim ko'rsatmasini tayyorlaydi."""
        self.generate.system_prompt = build_system_prompt(name, self.settings.tz_name)

    def save_state(self) -> None:
        """Holatni doimiy saqlash joyiga yozadi."""
        self.state_store.save(self.state)
