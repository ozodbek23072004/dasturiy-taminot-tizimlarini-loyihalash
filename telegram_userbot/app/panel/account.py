"""Panel uchun Telegram ma’lumotlari va har bir ulanishga alohida tasdiqlar."""

import base64
import secrets
import time
from dataclasses import dataclass
from io import BytesIO

from PIL import Image, ImageOps
from telethon import types, utils

from app.account_actions import AccountActions, Confirmation, PAGE_SIZE, UsageError
from app.account_commands import CONFIRM_SECONDS
from app.panel.knowledge import MAX_BYTES

MAX_PIXELS = 20_000_000
PHOTO_SIDE = 1024
JPEG_QUALITY = 90
TOKEN_BYTES = 24
TELEGRAM_SERVICE_ID = 777000


def profile_jpeg(encoded: str) -> bytes:
    """Rasmni tekshiradi va metama’lumotlarsiz kvadrat JPEG tayyorlaydi."""
    try:
        raw = base64.b64decode(encoded, validate=True)
        if len(raw) > MAX_BYTES:
            raise UsageError("Rasm hajmi 2 MB dan oshmasin.")
        with Image.open(BytesIO(raw), formats=("JPEG", "PNG")) as image:
            if image.width * image.height > MAX_PIXELS:
                raise UsageError("Rasm 20 megapikseldan oshmasin.")
            image = ImageOps.exif_transpose(image).convert("RGBA")
            side = min(PHOTO_SIDE, *image.size)
            square = ImageOps.fit(image, (side, side))
            clean = Image.new("RGB", square.size, "white")
            clean.paste(square, mask=square.getchannel("A"))
            output = BytesIO()
            clean.save(output, "JPEG", quality=JPEG_QUALITY)
            return output.getvalue()
    except UsageError:
        raise
    except (Image.DecompressionBombError, ValueError, OSError, SyntaxError, OverflowError):
        raise UsageError("Yaroqli JPEG yoki PNG rasm tanlang.") from None


def _peer(entity) -> dict:
    kind = "Chat"
    if isinstance(entity, types.Channel) and entity.broadcast:
        kind = "Kanal"
    elif isinstance(entity, (types.Channel, types.Chat)):
        kind = "Guruh"
    return {"id": str(utils.get_peer_id(entity)), "name": utils.get_display_name(entity) or "Nomsiz",
            "username": getattr(entity, "username", None), "kind": kind}


@dataclass(frozen=True)
class _Pending:
    token: str
    session: str
    expires: float
    action: Confirmation


class PanelAccount:
    """Loyiha Telegram sessiyasiga tegishli panel amallari."""

    def __init__(self, actions: AccountActions, service: int) -> None:
        self.actions = actions
        self.client = actions.client
        self.service_ids = {service, TELEGRAM_SERVICE_ID}
        self.pending: _Pending | None = None

    def available(self, entity) -> bool:
        """Panelda boshqarish mumkin bo‘lgan manzillarni tekshiradi."""
        return (isinstance(entity, (types.User, types.Channel, types.Chat))
                and not getattr(entity, "is_self", False) and not getattr(entity, "deleted", False)
                and utils.get_peer_id(entity) not in self.service_ids)

    async def directory(self, kind: str, page: int) -> dict:
        """Chatlar yoki kontaktlar nomini va aniq Telegram ID sini qaytaradi."""
        rows, more = await self.actions.directory(kind, page)
        return {"items": [_peer(entity) for _, entity in rows if self.available(entity)], "more": more}

    async def messages(self, address: str, before: int) -> dict:
        """Tanlangan manzilni tekshiradi va bir sahifa matnni oladi."""
        entity = await self.actions.target(address)
        if not self.available(entity):
            raise UsageError("Bu suhbat panelda mavjud emas.")
        messages = await self.client.get_messages(entity, limit=PAGE_SIZE + 1, offset_id=before)
        items = [{"id": msg.id, "text": msg.raw_text or "[Media]", "out": bool(msg.out),
                  "date": msg.date.isoformat(), "author": utils.get_display_name(msg.sender) if msg.sender else ""}
                 for msg in messages[:PAGE_SIZE] if msg.chat_id == utils.get_peer_id(entity)]
        return {"peer": _peer(entity), "items": items, "more": len(messages) > PAGE_SIZE}

    def prepare(self, action: Confirmation, session: str) -> dict:
        """O‘chirishni joriy admin va akkauntga bog‘laydi."""
        token = secrets.token_urlsafe(TOKEN_BYTES)
        self.pending = _Pending(token, session, time.monotonic() + CONFIRM_SECONDS, action)
        return {"token": token, "prompt": action.prompt, "seconds": CONFIRM_SECONDS}

    async def confirm(self, token: str, session: str, accept: bool) -> str:
        """Bir martalik tasdiqni tekshiradi va amalni bajaradi yoki bekor qiladi."""
        item = self.pending
        if (not item or item.session != session or time.monotonic() >= item.expires
                or not secrets.compare_digest(item.token, token)):
            raise UsageError("Tasdiq eskirgan. Amalni qayta tanlang.")
        self.pending = None
        return await item.action.execute() if accept else "Bekor qilindi."
