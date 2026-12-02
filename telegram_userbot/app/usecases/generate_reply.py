"""Javob matnini tayyorlash.

Bu use case AI portidan javob oladi, uni insondek bo'laklarga ajratadi va
har bir bo'lak uchun tabiiy yozish vaqtini hisoblaydi. Telegram haqida
hech narsa bilmaydi.
"""

from __future__ import annotations

import random

from app.domain.events import ReplyGenerated, ReplySkipped
from app.domain.messages import ChatMessage
from app.domain.reply import ReplyPlan
from app.domain.splitting import SmartSplit, SplitStrategy
from app.ports import AIProvider, EventBus, HistoryStore


class GenerateReply:
    """Suhbat tarixi + yangi xabar asosida ReplyPlan qaytaradi."""

    def __init__(
        self,
        ai: AIProvider,
        history: HistoryStore,
        system_prompt: str,
        splitter: SplitStrategy | None = None,
        cps_min: float = 11.0,
        cps_max: float = 20.0,
        max_typing: float = 7.5,
        bus: EventBus | None = None,
    ) -> None:
        self.ai = ai
        self.history = history
        self.system_prompt = system_prompt
        self.splitter = splitter or SmartSplit()
        self.cps_min = cps_min
        self.cps_max = cps_max
        self.max_typing = max_typing
        self.bus = bus

    def build_messages(self, message: ChatMessage) -> list[dict]:
        """AI'ga yuboriladigan suhbat: tizim ko'rsatmasi + tarix + yangi xabar."""
        return [
            {"role": "system", "content": self.system_prompt},
            *self.history.get(message.sender_id),
            {"role": "user", "content": message.text},
        ]

    def _typing_seconds(self, part: str) -> float:
        """Bo'lakni yozish uchun ketadigan vaqt — real odam tezligida."""
        chars_per_second = random.uniform(self.cps_min, self.cps_max)
        return min(
            self.max_typing,
            len(part) / chars_per_second + random.uniform(0.3, 1.0),
        )

    async def _publish(self, event) -> None:
        """Hodisani e'lon qiladi (shina berilmagan bo'lsa — jim o'tadi)."""
        if self.bus is not None:
            await self.bus.publish(event)

    async def __call__(self, message: ChatMessage) -> ReplyPlan:
        raw = await self.ai.complete(self.build_messages(message))
        raw = (raw or "").strip()
        if not raw:
            await self._publish(
                ReplySkipped(chat_id=message.chat_id, reason="bo'sh javob")
            )
            return ReplyPlan()

        parts = self.splitter.split(raw)
        if not parts:
            await self._publish(
                ReplySkipped(chat_id=message.chat_id, reason="bo'laklanmadi")
            )
            return ReplyPlan()

        plan = ReplyPlan(
            parts=parts,
            typing_seconds=[self._typing_seconds(part) for part in parts],
            raw=raw,
        )
        await self._publish(
            ReplyGenerated(
                chat_id=message.chat_id,
                parts=plan.part_count,
                chars=plan.total_chars,
            )
        )
        return plan
