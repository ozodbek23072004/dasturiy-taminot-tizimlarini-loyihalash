"""REST API uchun so'rov va javob modellari (Pydantic).

Modellar hujjat vazifasini ham bajaradi: Swagger sahifasida maydonlar,
turlari va cheklovlari shu yerdan olinadi.
"""

from __future__ import annotations

from pydantic import BaseModel, Field


class MessageIn(BaseModel):
    """Yangi xabar (savol) yuborish uchun so'rov."""

    text: str = Field(
        min_length=1,
        max_length=4096,
        description="Xabar matni",
        examples=["Bugun darslar qanday o'tdi?"],
    )
    sender_id: int | None = Field(
        default=None,
        gt=0,
        description="Yuboruvchi ID (berilmasa chat_id olinadi)",
    )
    message_id: int = Field(default=0, ge=0, description="Xabar raqami")


class ReplyOut(BaseModel):
    """AI javobi va uning bo'laklari."""

    chat_id: int
    parts: list[str] = Field(description="Xabar bo'lib yuborilgan qismlar")
    raw: str = Field(description="AI qaytargan to'liq matn")
    sent: bool = Field(description="Javob yuborildimi (limit tugamagan bo'lsa)")
    typing_seconds: list[float] = Field(description="Har bo'lak uchun yozish vaqti")


class MessageOut(BaseModel):
    """Tarixdagi bitta xabar."""

    role: str
    content: str


class ChatSummary(BaseModel):
    """Chat haqida qisqa ma'lumot."""

    chat_id: int
    message_count: int


class ChatMessages(BaseModel):
    """Chat tarixi."""

    chat_id: int
    messages: list[MessageOut]


class HealthOut(BaseModel):
    """Xizmat holati."""

    status: str
    uptime_seconds: float
    ai_enabled: bool
    ai_provider: str
    model: str
    history_backend: str
    split_strategy: str
    replies_sent: int


class WhoAmI(BaseModel):
    """Joriy API kalitning roli va himoya holati."""

    role: str = Field(description="Rol: viewer, operator yoki admin")
    auth_enabled: bool = Field(description="API kalitlari sozlanganmi")
