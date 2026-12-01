"""Predmet sohasi xatolari.

Validatsiya xatolari interfeysda emas, shu yerda — obyekt yaratilayotganda
ko'tariladi. Interfeys (Telegram, konsol, REST) faqat xatoni ushlab,
foydalanuvchiga tushunarli xabar ko'rsatadi.
"""

from __future__ import annotations


class DomainError(ValueError):
    """Predmet sohasi qoidasi buzildi."""


class InvalidChatError(DomainError):
    """chat_id noto'g'ri (musbat butun son bo'lishi kerak)."""


class InvalidUserError(DomainError):
    """Foydalanuvchi identifikatori yoki profili noto'g'ri."""


class EmptyMessageError(DomainError):
    """Xabar matni bo'sh — stiker, rasm yoki bo'sh satr."""


class MessageTooLongError(DomainError):
    """Xabar ruxsat etilgan uzunlikdan oshib ketdi."""
