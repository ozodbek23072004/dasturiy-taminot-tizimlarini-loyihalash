"""Hodisalar shinasi — bitta jarayon ichidagi publish/subscribe.

Port: `app.ports.EventBus`. Bu bajarilish tarmoqqa chiqmaydi: obunachilar
ro'yxati xotirada turadi, `publish()` esa ularni navbat bilan chaqiradi.

Uchta muhim xususiyat:

- **Tartib** — obunachilar ro'yxatga olingan tartibda chaqiriladi.
- **Izolyatsiya** — bitta ishlovchi xato bersa, qolganlari baribir
  hodisani oladi; xato jurnalga yoziladi.
- **Sinxron va asinxron** — ishlovchi oddiy funksiya ham, `async def` ham
  bo'lishi mumkin.
"""

from __future__ import annotations

import inspect
from collections import defaultdict
from collections.abc import Awaitable, Callable

from app.config import log
from app.domain.events import Event

Handler = Callable[[Event], Awaitable[None] | None]


class AsyncEventBus:
    """`EventBus` portining xotiradagi bajarilishi."""

    def __init__(self) -> None:
        self._handlers: dict[type[Event], list[Handler]] = defaultdict(list)
        self.published = 0
        self.errors = 0

    # ── obuna ────────────────────────────────────────────────────────────────
    def subscribe(self, event_type: type[Event], handler: Handler) -> None:
        """Ishlovchini hodisa turiga obuna qiladi.

        `Event` ning o'ziga obuna bo'lsa — barcha hodisalar keladi.
        """
        if not isinstance(event_type, type) or not issubclass(event_type, Event):
            raise TypeError(f"hodisa turi bo'lishi kerak: {event_type!r}")
        if not callable(handler):
            raise TypeError(f"ishlovchi chaqiriladigan bo'lishi kerak: {handler!r}")
        self._handlers[event_type].append(handler)

    def subscribers(self, event_type: type[Event] | None = None) -> int:
        """Obunachilar soni (tur bo'yicha yoki jami)."""
        if event_type is None:
            return sum(len(items) for items in self._handlers.values())
        return sum(
            len(items)
            for kind, items in self._handlers.items()
            if issubclass(event_type, kind)
        )

    # ── e'lon qilish ─────────────────────────────────────────────────────────
    async def publish(self, event: Event) -> int:
        """Hodisani barcha mos ishlovchilarga yetkazadi.

        Qaytaradi: nechta ishlovchi muvaffaqiyatli chaqirildi.
        """
        if not isinstance(event, Event):
            raise TypeError(f"Event kutilgan edi, berildi: {type(event).__name__}")

        self.published += 1
        delivered = 0

        for event_type, handlers in list(self._handlers.items()):
            if not isinstance(event, event_type):
                continue
            for handler in list(handlers):
                try:
                    result = handler(event)
                    if inspect.isawaitable(result):
                        await result
                    delivered += 1
                except Exception:  # noqa: BLE001 — bitta ishlovchi qolganini to'xtatmasin
                    self.errors += 1
                    log.exception(
                        "Hodisa ishlovchisi xato berdi: %s → %s",
                        event.name,
                        getattr(handler, "__name__", type(handler).__name__),
                    )
        return delivered
