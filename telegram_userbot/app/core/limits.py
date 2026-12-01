"""Anti-ban: javob yuborish chastotasini cheklash.

Telegram bir akkauntdan juda ko'p xabar yuborilsa cheklov qo'yadi (FloodWait)
yoki akkauntni bloklaydi. Shu sababli daqiqa va soat uchun limit saqlanadi.
"""

from __future__ import annotations

import time
from collections import deque

from app.config import MAX_RPH, MAX_RPM

# oxirgi 1000 ta javobning vaqt belgilari (monotonic — soat o'zgarishiga chidamli)
_reply_times: deque[float] = deque(maxlen=1000)


def record_reply() -> None:
    """Muvaffaqiyatli yuborilgan javobni qayd etadi."""
    _reply_times.append(time.monotonic())


def rate_limited(per_minute: int | None = None, per_hour: int | None = None) -> bool:
    """Limit tugagan bo'lsa True qaytaradi."""
    per_minute = MAX_RPM if per_minute is None else per_minute
    per_hour = MAX_RPH if per_hour is None else per_hour

    now = time.monotonic()
    while _reply_times and now - _reply_times[0] > 3600:
        _reply_times.popleft()

    last_minute = sum(1 for t in _reply_times if now - t <= 60)
    return last_minute >= per_minute or len(_reply_times) >= per_hour


def reset() -> None:
    """Hisoblagichni tozalash (testlar uchun)."""
    _reply_times.clear()


def counters() -> tuple[int, int]:
    """Hozirgi daqiqa va soatdagi javoblar soni."""
    now = time.monotonic()
    return (
        sum(1 for t in _reply_times if now - t <= 60),
        len(_reply_times),
    )
