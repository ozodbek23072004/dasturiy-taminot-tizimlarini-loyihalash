"""Tayyor javobni yetkazish.

Use case faqat portlarga murojaat qiladi: MessageSender, HistoryStore va
RateLimiter. Yuborish "qanday" bo'lishi (Telegram, konsol, test) bu yerda
muhim emas.
"""

from __future__ import annotations

import asyncio
import random

from app.config import log
from app.domain.messages import ChatMessage
from app.domain.rate_limit import RateLimiter
from app.domain.reply import ReplyPlan
from app.ports import HistoryStore, MessageSender


class DeliverReply:
    """Javobni bo'laklab, insondek pauzalar bilan yuboradi."""

    def __init__(
        self,
        sender: MessageSender,
        history: HistoryStore,
        limiter: RateLimiter,
        gap_min: float = 0.4,
        gap_max: float = 1.3,
        reply_to_chance: float = 0.25,
    ) -> None:
        self.sender = sender
        self.history = history
        self.limiter = limiter
        self.gap_min = gap_min
        self.gap_max = gap_max
        self.reply_to_chance = reply_to_chance

    async def __call__(self, message: ChatMessage, plan: ReplyPlan) -> bool:
        if plan.is_empty:
            return False

        if not self.limiter.allow():
            log.warning(
                "Rate limit (%s/min, %s/soat) — javob o'tkazib yuborildi",
                self.limiter.per_minute,
                self.limiter.per_hour,
            )
            return False

        await self.sender.mark_read(message.chat_id)

        last_index = plan.part_count - 1
        sent = False
        for index, part in enumerate(plan.parts):
            await self.sender.typing(message.chat_id, plan.typing_for(index))

            reply_to = None
            if index == 0 and message.message_id and random.random() < self.reply_to_chance:
                reply_to = message.message_id

            if await self.sender.send(message.chat_id, part, reply_to=reply_to):
                self.limiter.record()
                sent = True

            if index < last_index:
                await asyncio.sleep(random.uniform(self.gap_min, self.gap_max))

        if sent:
            self.history.append(
                message.sender_id,
                message.text,
                plan.raw or " ".join(plan.parts),
            )
            log.info(
                "Javob: %s → %d bo'lak, %d belgi",
                message.sender_id,
                plan.part_count,
                plan.total_chars,
            )
        return sent
