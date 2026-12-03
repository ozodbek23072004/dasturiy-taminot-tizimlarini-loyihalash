"""REST yo'llari — yadro ustidagi yupqa qatlam.

Handler'lar hech qanday biznes qoidasini yozmaydi: ular so'rovni
`ChatMessage` ga aylantiradi, use case'ni chaqiradi va natijani JSON
qilib qaytaradi. Xatolar HTTP kodlariga shu yerda o'giriladi.
"""

from __future__ import annotations

import time

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import PlainTextResponse

from app.api.auth import Role, require_role
from app.api.schemas import (
    ChatMessages,
    ChatSummary,
    HealthOut,
    MessageIn,
    ReplyOut,
    WhoAmI,
)
from app.container import Container
from app.domain.errors import DomainError
from app.domain.messages import ChatMessage

router = APIRouter()


def get_container(request: Request) -> Container:
    """Joriy ilovadagi konteyner (bog'liqliklar bir marta yasaladi)."""
    return request.app.state.container


@router.get(
    "/health",
    response_model=HealthOut,
    tags=["health"],
    summary="Xizmat holati",
)
def health(request: Request) -> HealthOut:
    """Bot ishlayaptimi, qaysi provayder va model bilan."""
    container = get_container(request)
    settings = container.settings
    return HealthOut(
        status="ok",
        uptime_seconds=round(time.time() - container.started_at, 1),
        ai_enabled=container.state.ai_enabled,
        ai_provider=settings.ai_provider,
        model=settings.ai_model,
        history_backend=settings.history_backend,
        split_strategy=settings.split_strategy,
        replies_sent=len(getattr(container.sender, "sent", [])),
    )


@router.get(
    "/metrics",
    response_class=PlainTextResponse,
    tags=["monitoring"],
    summary="Prometheus ko'rsatkichlari",
)
def metrics(request: Request) -> PlainTextResponse:
    """Ko'rsatkichlarni Prometheus matn formatida qaytaradi (scrape uchun)."""
    container = get_container(request)
    registry = request.app.state.metrics

    registry.describe("userbot_uptime_seconds", "Xizmat ishlagan vaqt (sekund)")
    registry.describe("userbot_ai_enabled", "AI yoqilganmi (1 yoki 0)")
    registry.describe("userbot_replies_sent", "Yuborilgan javoblar soni")

    registry.gauge("userbot_uptime_seconds", time.time() - container.started_at)
    registry.gauge("userbot_ai_enabled", 1 if container.state.ai_enabled else 0)
    registry.gauge(
        "userbot_replies_sent",
        float(len(getattr(container.sender, "sent", []))),
    )

    return PlainTextResponse(registry.render())


@router.get(
    "/whoami",
    response_model=WhoAmI,
    tags=["auth"],
    summary="Joriy API kalitning roli",
    responses={401: {"description": "Kalit yaroqsiz"}},
)
def whoami(
    request: Request,
    role: Role = Depends(require_role(Role.viewer)),
) -> WhoAmI:
    """Kalit qaysi rolga ega ekanini qaytaradi."""
    settings = request.app.state.settings
    return WhoAmI(role=role.value, auth_enabled=bool(settings.api_keys))


@router.get(
    "/chats",
    response_model=list[ChatSummary],
    tags=["chats"],
    summary="Chatlar ro'yxati",
    dependencies=[Depends(require_role(Role.viewer))],
    responses={401: {"description": "Kalit yaroqsiz"}},
)
def list_chats(request: Request) -> list[ChatSummary]:
    """Tarixi bor chatlar va ulardagi xabarlar soni."""
    container = get_container(request)
    return [
        ChatSummary(chat_id=chat_id, message_count=len(container.history.get(chat_id)))
        for chat_id in container.history.chats()
    ]


@router.get(
    "/chats/{chat_id}/messages",
    response_model=ChatMessages,
    tags=["chats"],
    summary="Chat tarixi",
    dependencies=[Depends(require_role(Role.viewer))],
    responses={401: {"description": "Kalit yaroqsiz"}, 404: {"description": "Chat topilmadi"}},
)
def chat_messages(chat_id: int, request: Request) -> ChatMessages:
    """Shu chat uchun saqlangan oxirgi xabarlar."""
    container = get_container(request)
    if chat_id not in container.history.chats():
        raise HTTPException(status_code=404, detail="Chat topilmadi")

    return ChatMessages(
        chat_id=chat_id,
        messages=container.history.get(chat_id),
    )


@router.post(
    "/chats/{chat_id}/messages",
    response_model=ReplyOut,
    status_code=status.HTTP_201_CREATED,
    tags=["chats"],
    summary="Xabar yuborish va AI javobini olish",
    dependencies=[Depends(require_role(Role.operator))],
    responses={400: {"description": "Xabar qoidasi buzildi"}, 401: {"description": "Kalit yaroqsiz"}, 403: {"description": "Ruxsat yo'q"}, 429: {"description": "Limit tugadi"}},
)
async def create_message(chat_id: int, payload: MessageIn, request: Request) -> ReplyOut:
    """Xabarni qabul qiladi, AI javobini tayyorlaydi va bo'laklab yuboradi."""
    container = get_container(request)

    try:
        message = ChatMessage(
            chat_id=chat_id,
            sender_id=payload.sender_id or chat_id,
            text=payload.text,
            message_id=payload.message_id,
        )
    except DomainError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    plan = await container.generate(message)
    if plan.is_empty:
        raise HTTPException(status_code=502, detail="AI javob qaytarmadi")

    sent = await container.deliver(message, plan)
    if not sent:
        raise HTTPException(status_code=429, detail="Javob limiti tugagan")

    return ReplyOut(
        chat_id=chat_id,
        parts=plan.parts,
        raw=plan.raw,
        sent=sent,
        typing_seconds=plan.typing_seconds,
    )


@router.delete(
    "/chats/{chat_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    tags=["chats"],
    summary="Chat tarixini tozalash",
    dependencies=[Depends(require_role(Role.admin))],
    responses={401: {"description": "Kalit yaroqsiz"}, 403: {"description": "Faqat admin uchun"}},
)
def clear_chat(chat_id: int, request: Request) -> None:
    """Shu chatning suhbat tarixini o'chiradi."""
    container = get_container(request)
    container.history.clear(chat_id)
