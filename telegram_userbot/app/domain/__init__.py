"""Predmet sohasi: obyektlar, qoidalar va matn bilan ishlash.

Bu qatlamdagi kod hech qanday tashqi kutubxonaga (telethon, openai) tayanmaydi.
Shuning uchun uni alohida — tarmoqsiz, bazasiz — sinash mumkin.
"""

from app.domain.messages import BotState, ChatMessage
from app.domain.rate_limit import RateLimiter
from app.domain.reply import ReplyPlan
from app.domain.text import split_reply, strip_formatting

__all__ = [
    "BotState",
    "ChatMessage",
    "RateLimiter",
    "ReplyPlan",
    "split_reply",
    "strip_formatting",
]
