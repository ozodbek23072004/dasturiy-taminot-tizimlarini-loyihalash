"""Foydalanuvchi profili — suhbatdosh haqidagi minimal ma'lumot.

Bot javob yozishda kim bilan gaplashayotganini bilishi kerak: kontaktmi,
qaysi tilda yozadi, qanday murojaat qilish mumkin. Bu obyekt Telegram'ning
`User` obyektidan farq qiladi — unda faqat bizga kerakli maydonlar bor.
"""

from __future__ import annotations

from dataclasses import dataclass

from app.domain.errors import InvalidUserError

MAX_NAME_LENGTH = 64
LANGUAGES = {"uz", "ru", "en"}


@dataclass(frozen=True)
class UserProfile:
    """Suhbatdoshning profili (yadro ko'rinishida)."""

    user_id: int
    name: str = ""
    language: str = "uz"
    is_contact: bool = False
    is_bot: bool = False

    def __post_init__(self) -> None:
        if not isinstance(self.user_id, int) or self.user_id <= 0:
            raise InvalidUserError(
                f"user_id musbat butun son bo'lishi kerak, berildi: {self.user_id!r}"
            )
        if len(self.name) > MAX_NAME_LENGTH:
            raise InvalidUserError(
                f"ism {MAX_NAME_LENGTH} belgidan uzun: {len(self.name)}"
            )
        if self.language not in LANGUAGES:
            raise InvalidUserError(
                f"qo'llab-quvvatlanmaydigan til: {self.language!r}"
            )

    @property
    def display_name(self) -> str:
        """Ism bo'lmasa — neytral nom."""
        return self.name.strip() or f"foydalanuvchi #{self.user_id}"

    @property
    def is_known(self) -> bool:
        """Kontaktlar ro'yxatidagi tanish odam."""
        return self.is_contact
