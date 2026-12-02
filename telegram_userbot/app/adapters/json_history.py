"""Suhbat tarixi adapteri — faylda (JSON) saqlanadi.

Repository andozasi: `MemoryHistory` bilan bir xil `HistoryStore` portini
bajaradi, shuning uchun ularni almashtirish uchun boshqa kod o'zgarmaydi.
Farqi faqat saqlash joyida — bot qayta ishga tushganda tarix yo'qolmaydi.

Port: app.ports.HistoryStore
"""

from __future__ import annotations

import json
import time
from pathlib import Path

from app.config import log


class JsonHistory:
    """Foydalanuvchi → oxirgi xabarlar, `history.json` faylida."""

    def __init__(self, path: Path | str, size: int = 12) -> None:
        self.path = Path(path)
        self.size = size
        self._chats: dict[int, dict] = self._load()

    # ── fayl bilan ishlash ───────────────────────────────────────────────────
    def _load(self) -> dict[int, dict]:
        if not self.path.exists():
            return {}
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            log.warning("Tarix fayli o'qilmadi (%s) — bo'sh tarix bilan davom", exc)
            return {}

        chats: dict[int, dict] = {}
        for key, value in (data.get("chats") or {}).items():
            try:
                chats[int(key)] = value
            except (TypeError, ValueError):
                continue
        return chats

    def _save(self) -> None:
        payload = {
            "updated_at": int(time.time()),
            "chats": {str(k): v for k, v in self._chats.items()},
        }
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self.path.write_text(
                json.dumps(payload, ensure_ascii=False), encoding="utf-8"
            )
        except OSError as exc:
            log.warning("Tarixni faylga yozib bo'lmadi: %s", exc)

    def _chat(self, user_id: int) -> dict:
        return self._chats.setdefault(user_id, {"updated": 0.0, "messages": []})

    # ── port metodlari ───────────────────────────────────────────────────────
    def get(self, user_id: int) -> list[dict]:
        """Chat tarixini qaytaradi (oxirgi `size` ta xabar)."""
        chat = self._chats.get(user_id)
        if not chat:
            return []
        return list(chat.get("messages", []))[-self.size:]

    def append(self, user_id: int, user_text: str, assistant_text: str) -> None:
        """Suhbatga savol va javobni qo'shib, faylga yozadi."""
        chat = self._chat(user_id)
        messages = chat.setdefault("messages", [])
        messages.append({"role": "user", "content": user_text})
        messages.append({"role": "assistant", "content": assistant_text})
        chat["messages"] = messages[-self.size:]
        chat["updated"] = time.time()
        self._save()

    def clear(self, chat_id: int) -> None:
        """Chat tarixini o'chiradi."""
        if self._chats.pop(chat_id, None) is not None:
            self._save()

    def chats(self) -> list[int]:
        """Tarixi bor chatlar ro'yxati."""
        return sorted(self._chats)

    def cleanup(self, ttl_seconds: int) -> int:
        """TTL dan eski suhbatlarni o'chiradi, tozalanganlar sonini qaytaradi."""
        now = time.time()
        stale = [
            user_id
            for user_id, chat in self._chats.items()
            if now - float(chat.get("updated", 0.0)) > ttl_seconds
        ]
        for user_id in stale:
            self._chats.pop(user_id, None)
        if stale:
            self._save()
            log.info("Janitor: %d ta eski suhbat tozalandi", len(stale))
        return len(stale)

    def __len__(self) -> int:
        return len(self._chats)
