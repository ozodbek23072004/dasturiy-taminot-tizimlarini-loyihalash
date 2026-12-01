"""Anti-ban qoidasi: javob yuborish chastotasi.

Bu ham yadro qoidasi, shuning uchun domain qatlamida turadi va faqat
standart kutubxonaga tayanadi.
"""

from __future__ import annotations

import time
from collections import deque


class RateLimiter:
    """Daqiqa va soat uchun javob limitini saqlaydi."""

    def __init__(self, per_minute: int, per_hour: int, maxlen: int = 1000) -> None:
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
        now = time.monotonic()
        self._trim(now)
        return (
            sum(1 for t in self._times if now - t <= 60),
            len(self._times),
        )

    def reset(self) -> None:
        self._times.clear()
