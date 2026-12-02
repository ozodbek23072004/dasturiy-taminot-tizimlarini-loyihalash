"""Javobni bo'laklash andozalari — Strategy.

`GenerateReply` javobni qanday bo'lishini bilmaydi: unga faqat `SplitStrategy`
beriladi. Qaysi usul ishlatilishi `SPLIT_STRATEGY` sozlamasida tanlanadi,
shuning uchun kodni o'zgartirmasdan xatti-harakatni almashtirish mumkin.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from app.domain.text import split_reply, strip_formatting


class SplitStrategy(Protocol):
    """Javob matnini xabarlarga bo'lish shartnomasi."""

    def split(self, text: str) -> list[str]:
        """Matnni xabarlarga bo'ladi."""
        ...


@dataclass(frozen=True)
class WholeReply:
    """Qisqa javob: har doim bitta xabar bo'lib ketadi."""

    def split(self, text: str) -> list[str]:
        """Matnni bitta bo'lak qilib qaytaradi."""
        text = strip_formatting(text)
        return [text] if text else []


@dataclass(frozen=True)
class SmartSplit:
    """O'rta javob: gaplar bo'yicha, ko'pi bilan `max_parts` bo'lak."""

    max_parts: int = 3
    soft_limit: int = 160

    def split(self, text: str) -> list[str]:
        """Gaplar bo'yicha, ko'pi bilan `max_parts` bo'lak."""
        return split_reply(text, max_parts=self.max_parts, soft_limit=self.soft_limit)


@dataclass(frozen=True)
class ParagraphSplit:
    """Uzun javob: avval paragraflar bo'yicha, keyin gaplar bo'yicha."""

    max_parts: int = 4
    soft_limit: int = 220

    def split(self, text: str) -> list[str]:
        """Avval paragraflar, keyin gaplar bo'yicha bo'ladi."""
        text = strip_formatting(text)
        if not text:
            return []

        blocks = [block.strip() for block in text.split("\n\n") if block.strip()]
        if len(blocks) <= 1:
            return split_reply(text, max_parts=self.max_parts, soft_limit=self.soft_limit)

        if len(blocks) > self.max_parts:
            blocks = (
                blocks[: self.max_parts - 1]
                + ["\n\n".join(blocks[self.max_parts - 1:])]
            )
        return blocks
