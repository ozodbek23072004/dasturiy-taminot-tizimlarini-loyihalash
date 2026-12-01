"""Matn bilan ishlash yordamchilari.

AI javoblari ko'pincha markdown va ro'yxatlar bilan keladi — odam esa bunday
yozmaydi. Bu modul matnni "insonlashtiradi" va uni 1-3 ta qisqa xabarga bo'ladi.
"""

from __future__ import annotations

import re

# Gap oxiri belgilaridan keyingi bo'shliq yoki qator ko'chirish — bo'lish nuqtasi
_SENTENCE_RE = re.compile(r"(?<=[.!?…])\s+|\n+")


def strip_formatting(text: str) -> str:
    """AI'ga xos markdown belgilarini olib tashlaydi."""
    text = re.sub(r"\*\*(.+?)\*\*", r"\1", text)
    text = re.sub(r"(?<!\w)__(.+?)__(?!\w)", r"\1", text)
    text = re.sub(r"`([^`]+)`", r"\1", text)
    text = re.sub(r"^#{1,6}\s*", "", text, flags=re.M)
    text = re.sub(r"^\s*[-*•]\s+", "", text, flags=re.M)
    text = re.sub(r"^\s*\d+[.)]\s+", "", text, flags=re.M)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def split_reply(text: str, max_parts: int = 3, soft_limit: int = 160) -> list[str]:
    """Uzun javobni insondek 1-3 ta qisqa xabarga bo'ladi.

    Mantiq: matn gaplarga bo'linadi, gaplar `soft_limit` belgigacha
    birlashtiriladi, oxirida `max_parts` dan oshgan qismi bitta xabarga
    jamlanadi.
    """
    text = strip_formatting(text)
    if not text:
        return []
    if len(text) <= 90 and "\n" not in text:
        return [text]

    pieces = [p.strip() for p in _SENTENCE_RE.split(text) if p.strip()]
    chunks: list[str] = []
    current = ""
    for piece in pieces:
        candidate = f"{current} {piece}".strip() if current else piece
        if len(candidate) <= soft_limit:
            current = candidate
        else:
            if current:
                chunks.append(current)
            current = piece
    if current:
        chunks.append(current)

    if len(chunks) > max_parts:                     # qolganini bitta xabarga jamlaymiz
        chunks = chunks[: max_parts - 1] + [" ".join(chunks[max_parts - 1:])]
    return chunks[:max_parts]
