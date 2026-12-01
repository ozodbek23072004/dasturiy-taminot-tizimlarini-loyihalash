"""Kelgan xabarga javob berish kerakmi — biznes qoidasi.

Qoida yadroda, Telegram'da emas: shu sababli bu funksiyani testda
osongina tekshirish mumkin.
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field

from app.domain.messages import BotState, ChatMessage


@dataclass(frozen=True)
class ReplyPolicy:
    """Javob berish shartlari (config'dan to'ldiriladi)."""

    only_contacts: bool = False
    max_age_seconds: int = 300
    reply_chance: float = 1.0
    ignored_ids: frozenset[int] = field(default_factory=frozenset)


class ShouldReply:
    """Xabar javobga loyiqmi — ha/yo'q."""

    def __init__(self, policy: ReplyPolicy) -> None:
        self.policy = policy

    def __call__(self, message: ChatMessage, state: BotState) -> bool:
        policy = self.policy

        if not message.is_private:
            return False
        if message.is_bot or message.is_service:
            return False
        if message.sender_id in policy.ignored_ids:
            return False
        if policy.only_contacts and not message.is_contact:
            return False
        if message.is_empty:
            return False

        # bot qayta ishga tushganda eski xabarlarga javob bermaymiz
        if message.age_seconds > policy.max_age_seconds:
            return False

        if not state.is_active(message.chat_id):
            return False

        # ixtiyoriy: ba'zi xabarlarga javob bermaslik
        return random.random() <= policy.reply_chance
