"""Javob rejasi — yuboriladigan bo'laklar va yozish davomiyligi.

Bu obyekt "nima yuboriladi" degan savolga javob beradi. Yuborishning o'zi
adapter ishi, shuning uchun bu yerda tarmoq kodi yo'q.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class ReplyPlan:
    """Bitta javobning "rejasi": nechta bo'lak, qancha vaqt yozish."""

    parts: list[str] = field(default_factory=list)
    typing_seconds: list[float] = field(default_factory=list)
    raw: str = ""                       # AI qaytargan to'liq matn (tarix uchun)

    @property
    def is_empty(self) -> bool:
        """Rejada yuboriladigan bo'lak yo'qmi."""
        return not self.parts

    @property
    def part_count(self) -> int:
        """Bo'laklar soni."""
        return len(self.parts)

    @property
    def total_chars(self) -> int:
        """Barcha bo'laklardagi belgilar soni."""
        return sum(len(part) for part in self.parts)

    @property
    def total_typing_seconds(self) -> float:
        """«Yozmoqda...» uchun jami vaqt."""
        return sum(self.typing_seconds)

    def typing_for(self, index: int) -> float:
        """Shu bo'lak uchun oldindan hisoblangan yozish vaqti."""
        if 0 <= index < len(self.typing_seconds):
            return self.typing_seconds[index]
        return 0.0
