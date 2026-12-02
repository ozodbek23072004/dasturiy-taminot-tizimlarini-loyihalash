"""Debounce xizmati — ketma-ket kelgan xabarlarni birlashtirish.

Odam chatda ko'p hollarda bir fikrni 2-3 ta qisqa xabarga bo'lib yozadi:

    «salom»
    «ishlaring qalay?»
    «bugun darsga borasanmi?»

Bot ularning har biriga alohida javob bersa, robotga o'xshab qoladi.
Shu sababli xabar kelgach qisqa pauza qilinadi va shu vaqt ichida yana
xabar kelsa, matnlar bitta so'rovga jamlanadi.

Bu xizmat Telegram'ni bilmaydi: unga faqat `ChatMessage` beriladi.
"""

from __future__ import annotations

from collections import defaultdict

from app.domain.messages import ChatMessage


class DebounceBuffer:
    """Foydalanuvchi bo'yicha yig'ilgan matnlarni saqlaydi."""

    def __init__(self) -> None:
        self._pending: dict[int, list[str]] = defaultdict(list)
        self._last_id: dict[int, int] = {}

    def add(self, message: ChatMessage) -> None:
        """Xabarni navbatga qo'shadi va oxirgi xabar deb belgilaydi."""
        self._pending[message.sender_id].append(message.text)
        self._last_id[message.sender_id] = message.message_id

    def is_latest(self, sender_id: int, message_id: int) -> bool:
        """Shu xabar hanuz oxirgi bo'lsa True (pauza tugagan)."""
        return self._last_id.get(sender_id) == message_id

    def pop(self, sender_id: int) -> str:
        """Yig'ilgan matnlarni bitta satrga birlashtiradi va navbatni bo'shatadi."""
        parts = self._pending.pop(sender_id, [])
        self._last_id.pop(sender_id, None)
        return "\n".join(part for part in parts if part.strip())

    def pending_count(self, sender_id: int) -> int:
        """Kutilayotgan chatlar soni."""
        return len(self._pending.get(sender_id, ()))

    def clear(self, sender_id: int) -> None:
        """Buferni tozalaydi."""
        self._pending.pop(sender_id, None)
        self._last_id.pop(sender_id, None)
