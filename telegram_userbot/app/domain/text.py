"""Yadro matn qoidalari.

Bu modul ataylab hech qanday tashqi kutubxonaga bog'lanmagan: faqat `re`
va Python standart kutubxonasi. Shu sababli uni Telegram ham, OpenAI ham
bo'lmagan muhitda ham sinash mumkin.
"""

from __future__ import annotations

import re

_SENTENCE_RE = re.compile(r"(?<=[.!?…])\s+|\n+")


def strip_formatting(text: str) -> str:
    """AI'ga xos markdown belgilarini olib tashlaydi — odam bunday yozmaydi."""
    text = re.sub(r"\*\*(.+?)\*\*", r"\1", text)
    text = re.sub(r"(?<!\w)__(.+?)__(?!\w)", r"\1", text)
    text = re.sub(r"`([^`]+)`", r"\1", text)
    text = re.sub(r"^#{1,6}\s*", "", text, flags=re.M)
    text = re.sub(r"^\s*[-*•]\s+", "", text, flags=re.M)
    text = re.sub(r"^\s*\d+[.)]\s+", "", text, flags=re.M)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def split_reply(text: str, max_parts: int = 3, soft_limit: int = 160) -> list[str]:
    """Uzun javobni insondek 1-3 ta qisqa xabarga bo'ladi."""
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
