"""Suhbat tarixi adapteri — xotirada (RAM) saqlanadi.

Port: app.ports.HistoryStore. Har bir foydalanuvchi uchun oxirgi N ta
xabar saqlanadi va HISTORY_TTL dan eski suhbatlar janitor tomonidan
tozalanadi.
"""

from __future__ import annotations

import time
from collections import defaultdict, deque
from typing import Deque, Dict

from app.config import log


class MemoryHistory:
    """Foydalanuvchi → oxirgi xabarlar ro'yxati."""

    def __init__(self, size: int = 12) -> None:
        self.size = size
        self._history: Dict[int, Deque[dict]] = defaultdict(
            lambda: deque(maxlen=self.size)
        )
        self._last_activity: Dict[int, float] = {}

    def get(self, user_id: int) -> list[dict]:
        """Chat tarixini qaytaradi (oxirgi `size` ta xabar)."""
        return list(self._history.get(user_id, ()))

    def append(self, user_id: int, user_text: str, assistant_text: str) -> None:
        """Suhbatga savol va javobni qo'shadi."""
        self._history[user_id].append({"role": "user", "content": user_text})
        self._history[user_id].append({"role": "assistant", "content": assistant_text})
        self._last_activity[user_id] = time.time()

    def clear(self, chat_id: int) -> None:
        """Chat tarixini o'chiradi."""
        self._history.pop(chat_id, None)
        self._last_activity.pop(chat_id, None)

    def chats(self) -> list[int]:
        """Tarixi bor chatlar ro'yxati."""
        return sorted(self._history)

    def cleanup(self, ttl_seconds: int) -> int:
        """TTL dan eski suhbatlarni o'chiradi, tozalanganlar sonini qaytaradi."""
        now = time.time()
        stale = [uid for uid, ts in self._last_activity.items() if now - ts > ttl_seconds]
        for user_id in stale:
            self._history.pop(user_id, None)
            self._last_activity.pop(user_id, None)
        if stale:
            log.info("Janitor: %d ta eski suhbat tozalandi", len(stale))
        return len(stale)

    def __len__(self) -> int:
        return len(self._history)
