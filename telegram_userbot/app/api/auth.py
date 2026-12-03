"""API kalitlari orqali autentifikatsiya va vakolatlarni tekshirish.

REST API ochiq emas: foydalanuvchi har so'rovda `X-API-Key` sarlavhasida
kalit yuboradi, kalit esa rolga bog'langan. Rol qancha katta bo'lsa,
shuncha ko'p amal mumkin:

    viewer   → faqat o'qish (chatlar, tarix)
    operator → o'qish + xabar yuborish
    admin    → hammasi (tarixni tozalash ham)

Kalitlar `API_KEYS` muhit o'zgaruvchisidan o'qiladi:

    API_KEYS="kalit1:admin,kalit2:operator,kalit3:viewer"

Kalitlar `secrets.compare_digest` bilan solishtiriladi — bu vaqt bo'yicha
xujumning oldini oladi. Agar hech qanday kalit sozlanmagan bo'lsa, himoya
o'chiq qoladi: bu faqat lokal ishlab chiqish uchun qulaylik.
"""

from __future__ import annotations

import secrets
from enum import Enum

from fastapi import Header, HTTPException, Request, status


class Role(str, Enum):
    """Foydalanuvchi roli va uning huquqlari."""

    viewer = "viewer"
    operator = "operator"
    admin = "admin"

    @property
    def level(self) -> int:
        """Rolning darajasi: kattasi ko'proq huquqqa ega."""
        return _LEVELS[self.value]


_LEVELS = {"viewer": 1, "operator": 2, "admin": 3}


def resolve_role(keys: tuple[tuple[str, str], ...], api_key: str | None) -> Role | None:
    """Kalitga mos rolni qaytaradi; kalit yo'q yoki notanish bo'lsa `None`."""
    if not api_key:
        return None
    for known, role in keys:
        if secrets.compare_digest(known, api_key):
            return Role(role)
    return None


def require_role(required: Role):
    """Berilgan roldan past bo'lmagan foydalanuvchini talab qiluvchi bog'liqlik.

    Bog'liqlik `X-API-Key` sarlavhasini o'qiydi va uchta holatni ajratadi:

    - kalit yo'q yoki notanish → 401;
    - kalit bor, lekin roli yetmaydi → 403;
    - kalit mos kelsa → rol qaytariladi.
    """

    def dependency(
        request: Request,
        x_api_key: str | None = Header(default=None),
    ) -> Role:
        """Sarlavhadagi kalitni tekshirib, rolni qaytaradi yoki xato beradi."""
        settings = request.app.state.settings
        if not settings.api_keys:
            return Role.admin        # kalitlar sozlanmagan — himoya o'chiq

        role = resolve_role(settings.api_keys, x_api_key)
        if role is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="API kalit yaroqsiz yoki yuborilmagan",
                headers={"WWW-Authenticate": "ApiKey"},
            )
        if role.level < required.level:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Ruxsat yo'q: {required.value} roli kerak",
            )
        return role

    return dependency
