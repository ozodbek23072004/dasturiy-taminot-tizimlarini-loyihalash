"""Predmet sohasi obyektlarini ko'rsatadi: maydonlar va validatsiya.

    python -m demo.inspect_domain
"""

from __future__ import annotations

import textwrap
from dataclasses import fields

from app.domain.errors import DomainError
from app.domain.messages import BotState, ChatMessage
from app.domain.rate_limit import RateLimiter, RateState
from app.domain.reply import ReplyPlan
from app.domain.users import UserProfile

OBJECTS = [
    ("ChatMessage", "domain/messages.py", ChatMessage),
    ("UserProfile", "domain/users.py", UserProfile),
    ("ReplyPlan", "domain/reply.py", ReplyPlan),
    ("RateState", "domain/rate_limit.py", RateState),
    ("BotState", "domain/messages.py", BotState),
]


FIELD_WIDTH = 44


def field_lines(cls) -> list[str]:
    """Maydon nomlarini jadval ustuniga sig'adigan qatorlarga bo'ladi."""
    names = ", ".join(f.name for f in fields(cls))
    return textwrap.wrap(names, width=FIELD_WIDTH) or ["—"]


def main() -> None:
    print("PREDMET SOHASI OBYEKTLARI")
    print("=" * 78)
    print(f"{'Obyekt':<14}{'Fayl':<24}Maydonlar")
    print("-" * 78)
    for name, path, cls in OBJECTS:
        lines = field_lines(cls)
        print(f"{name:<14}{path:<24}{lines[0]}")
        for extra in lines[1:]:
            print(f"{'':<38}{extra}")

    print()
    print("VALIDATSIYA — obyekt yaratilishida tekshiriladi")
    print("=" * 78)

    cases = [
        ('ChatMessage(text="")', lambda: ChatMessage(chat_id=1, sender_id=1, text="")),
        ('ChatMessage(chat_id=0)', lambda: ChatMessage(chat_id=0, sender_id=1, text="salom")),
        ('ChatMessage(text="x" * 5000)',
         lambda: ChatMessage(chat_id=1, sender_id=1, text="x" * 5000)),
        ('UserProfile(user_id=1, language="de")',
         lambda: UserProfile(user_id=1, name="Ali", language="de")),
        ("RateLimiter(per_minute=0, per_hour=10)", lambda: RateLimiter(0, 10)),
    ]
    for label, factory in cases:
        try:
            factory()
        except DomainError as exc:
            print(f"  {label:<41} -> {type(exc).__name__}")
            print(f"  {'':<41}    {exc}")

    print()
    print("TO'G'RI OBYEKTLAR")
    print("=" * 78)
    message = ChatMessage(chat_id=1, sender_id=2, text="Salom, ishlaring qalay?")
    profile = UserProfile(user_id=2, name="Dilnoza", is_contact=True)
    plan = ReplyPlan(parts=["Salom!", "Ishlar yaxshi."], typing_seconds=[1.2, 1.5])
    state = RateLimiter(per_minute=6, per_hour=60).state()

    print(f"  ChatMessage  : chat={message.chat_id}, matn={message.text!r}, "
          f"uzunlik={len(message.text)}")
    print(f"  UserProfile  : {profile.display_name}, tanish={profile.is_known}, "
          f"til={profile.language}")
    print(f"  ReplyPlan    : {plan.part_count} bo'lak, {plan.total_chars} belgi, "
          f"yozish={plan.total_typing_seconds:.1f} s")
    print(f"  RateState    : daqiqa={state.minute_count}, soat={state.hour_count}")
    print(f"  BotState     : AI={'ON' if BotState().ai_enabled else 'OFF'}")



if __name__ == "__main__":
    main()
