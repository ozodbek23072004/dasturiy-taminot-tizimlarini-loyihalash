"""Tayyor ishlovchilar — jurnal, statistika va yig'ish.

Ishlovchi — oddiy funksiya yoki sinf nusxasi (`__call__` bilan). Ular
yadroni bilmaydi: faqat hodisani oladi va o'z ishini qiladi.
"""

from __future__ import annotations

from collections import Counter

from app.config import log
from app.domain.events import Event


class LogListener:
    """Har bir hodisani jurnalga yozadi va nomlarini eslab qoladi."""

    def __init__(self) -> None:
        self.seen: list[str] = []

    async def __call__(self, event: Event) -> None:
        """Hodisani jurnalga yozadi."""
        self.seen.append(event.name)
        log.info("Hodisa: %s", event.name)


class StatsListener:
    """Hodisalar bo'yicha hisoblagich — monitoring uchun asos."""

    def __init__(self) -> None:
        self.counts: Counter[str] = Counter()

    def __call__(self, event: Event) -> None:
        """Hisoblagichni oshiradi."""
        self.counts[event.name] += 1

    @property
    def total(self) -> int:
        """Jami qabul qilingan hodisalar soni."""
        return sum(self.counts.values())

    def snapshot(self) -> dict[str, int]:
        """Hisoblagichlarning nusxasi (tartiblangan)."""
        return dict(sorted(self.counts.items()))


class CollectListener:
    """Hodisalarni ro'yxatga yig'adi — test va demolarda qulay."""

    def __init__(self) -> None:
        self.events: list[Event] = []

    def __call__(self, event: Event) -> None:
        """Hodisani ro'yxatga qo'shadi."""
        self.events.append(event)

    @property
    def names(self) -> list[str]:
        """Yig'ilgan hodisalar nomlari."""
        return [event.name for event in self.events]
