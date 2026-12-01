"""Predmet sohasi: obyektlar, qoidalar va matn bilan ishlash.

Bu qatlamdagi kod hech qanday tashqi kutubxonaga (telethon, openai) tayanmaydi.
Shuning uchun uni alohida — tarmoqsiz, bazasiz — sinash mumkin.
"""

from app.domain.errors import (
    DomainError,
    EmptyMessageError,
    InvalidChatError,
    InvalidUserError,
    MessageTooLongError,
)
from app.domain.messages import MAX_TEXT_LENGTH, BotState, ChatMessage
from app.domain.rate_limit import RateLimiter, RateState
from app.domain.reply import ReplyPlan
from app.domain.text import split_reply, strip_formatting
from app.domain.users import UserProfile

__all__ = [
    "MAX_TEXT_LENGTH",
    "BotState",
    "ChatMessage",
    "DomainError",
    "EmptyMessageError",
    "InvalidChatError",
    "InvalidUserError",
    "MessageTooLongError",
    "RateLimiter",
    "RateState",
    "ReplyPlan",
    "UserProfile",
    "split_reply",
    "strip_formatting",
]
