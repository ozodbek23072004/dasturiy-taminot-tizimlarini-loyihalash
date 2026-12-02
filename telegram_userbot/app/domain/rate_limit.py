"""Anti-ban qoidasi: javob yuborish chastotasi.

Bu ham yadro qoidasi, shuning uchun domain qatlamida turadi va faqat
standart kutubxonaga tayanadi.

`RateState` — hisoblagichning shu ondagi surati: interfeys (konsol yoki
Telegram) uni foydalanuvchiga ko'rsatishi mumkin, lekin hisobni o'zi
o'zgartira olmaydi.
"""

from __future__ import annotations

import time
from collections import deque
from dataclasses import dataclass

from app.domain.errors import DomainError


@dataclass(frozen=True)
class RateState:
    """Limit holatining o'zgarmas surati."""

    minute_count: int
    hour_count: int
    window_start: float

    def remaining(self, per_minute: int, per_hour: int) -> tuple[int, int]:
        """Yana nechta javob yuborish mumkin — (daqiqa, soat)."""
        return (
            max(0, per_minute - self.minute_count),
            max(0, per_hour - self.hour_count),
        )


class RateLimiter:
    """Daqiqa va soat uchun javob limitini saqlaydi."""

    def __init__(self, per_minute: int, per_hour: int, maxlen: int = 1000) -> None:
        if per_minute <= 0 or per_hour <= 0:
            raise DomainError("limit qiymatlari musbat bo'lishi kerak")
        self.per_minute = per_minute
        self.per_hour = per_hour
        self._times: deque[float] = deque(maxlen=maxlen)

    def _trim(self, now: float) -> None:
        while self._times and now - self._times[0] > 3600:
            self._times.popleft()

    def allow(self) -> bool:
        """Limit tugamagan bo'lsa True."""
        now = time.monotonic()
        self._trim(now)
        last_minute = sum(1 for t in self._times if now - t <= 60)
        return last_minute < self.per_minute and len(self._times) < self.per_hour

    def record(self) -> None:
        """Muvaffaqiyatli yuborilgan javobni qayd etadi."""
        self._times.append(time.monotonic())

    def counts(self) -> tuple[int, int]:
        """Joriy daqiqa va soatdagi javoblar soni."""
        now = time.monotonic()
        self._trim(now)
        return (
            sum(1 for t in self._times if now - t <= 60),
            len(self._times),
        )

    def state(self) -> RateState:
        """Hisoblagichning hozirgi holati."""
        minute, hour = self.counts()
        window_start = self._times[0] if self._times else time.monotonic()
        return RateState(minute_count=minute, hour_count=hour, window_start=window_start)

    def reset(self) -> None:
        """Hisoblagichlarni nolga qaytaradi."""
        self._times.clear()
