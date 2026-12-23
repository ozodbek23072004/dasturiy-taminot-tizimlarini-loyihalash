"""Faqat admin uchun lidlar, Excel va hisobot qabul qiluvchisi."""

from contextlib import nullcontext
from datetime import datetime

from fastapi import APIRouter, HTTPException, Path, Query, Request
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from app.config import log
from app.panel.excel import MIME
from app.panel.leads import Status
from app.panel.reports import director_label, find_director
from app.panel.telegram import Manager

router = APIRouter(prefix="/projects/{key}")
MAX_ID = (1 << 52) - 1


class Recipient(BaseModel):
    """Telegram manzili va ikkinchi so‘rovda tasdiqlangan ID."""
    address: str = Field(pattern=r"^(?:@[A-Za-z][A-Za-z0-9_]{3,31}|[1-9][0-9]{0,15})$")
    confirm: int | None = Field(default=None, gt=0, le=MAX_ID)


@router.get("/leads")
async def leads(request: Request, key: str, status: Status | None = None,
                offset: int = Query(default=0, ge=0, le=MAX_ID)):
    """Bitta loyihaning filtrlangan lidlar sahifasini qaytaradi."""
    manager: Manager = request.app.state.manager
    manager.store.get(key)
    return manager.store.leads.page(key, status, offset)


@router.put("/leads/{uid}")
async def mark(request: Request, key: str, status: Status, uid: int = Path(gt=0, le=MAX_ID)):
    """Tanlangan lid holatini o‘zgartiradi."""
    manager: Manager = request.app.state.manager
    try:
        manager.store.leads.change(key, uid, status)
    except KeyError:
        raise HTTPException(404, "Lid topilmadi.") from None


@router.get("/leads.xlsx")
async def spreadsheet(request: Request, key: str):
    """Eng yangi Excel nusxasini yuklashga beradi."""
    manager: Manager = request.app.state.manager
    manager.store.get(key)
    try:
        path = await manager.exports.refresh(key)
    except KeyError:
        raise
    except Exception as exc:
        log.warning("Excel %s: %s", key, type(exc).__name__)
        raise HTTPException(503, "Excel faylini yaratib bo‘lmadi. Qayta urinib ko‘ring.") from None
    return FileResponse(path, media_type=MIME, filename=path.name)


@router.put("/director")
async def configure(request: Request, key: str, data: Recipient):
    """Avval Telegram akkauntini ko‘rsatadi, ID tasdiqlangach hisobotni yoqadi."""
    manager: Manager = request.app.state.manager
    project = manager.store.get(key)
    worker = manager.workers.get(key)
    if not worker or not worker.client.is_connected():
        raise HTTPException(409, "Avval loyihani Telegramga ulang.")
    try:
        user = await find_director(worker.client, data.address)
    except ValueError:
        raise HTTPException(422, "Akkaunt topilmadi. @username yoki so‘nggi chatdagi ID ni tekshiring.") from None
    if user.id in (project.account, manager.settings.telegram_service):
        raise HTTPException(422, "Direktorning alohida shaxsiy akkauntini ko‘rsating.")
    if data.confirm is None:
        return {"uid": user.id, "label": director_label(user)}
    async with manager.lock, worker.report_lock:
        if worker is not manager.workers.get(key) or user.id != data.confirm:
            raise HTTPException(409, "Akkaunt o‘zgardi. Qayta tekshiring.")
        manager.engine.reports.configure(key, user, datetime.now(manager.engine.zone))
        return manager.engine.reports.director(key)


@router.delete("/director")
async def disable(request: Request, key: str):
    """Pauzadagi loyiha uchun ham hisobotni o‘chiradi."""
    manager: Manager = request.app.state.manager
    async with manager.lock:
        manager.store.get(key)
        worker = manager.workers.get(key)
        async with worker.report_lock if worker else nullcontext():
            manager.engine.reports.configure(key, None, datetime.now(manager.engine.zone))


@router.get("/chats")
async def chats(request: Request, key: str, q: str = Query("", max_length=100),
                offset: int = Query(0, ge=0, le=MAX_ID), planned: bool = False):
    """Ism, username va ID bo‘yicha so‘nggi suhbatlarni topadi."""
    store = request.app.state.manager.store
    store.get(key)
    return store.archive.chats(key, q, offset, planned)


@router.get("/chats/{uid}")
async def thread(request: Request, key: str, uid: int = Path(gt=0, le=MAX_ID),
                 before: int = Query(MAX_ID, gt=0, le=MAX_ID)):
    """Tanlangan suhbatdagi xabarlar va faol rejani ko‘rsatadi."""
    manager: Manager = request.app.state.manager
    manager.store.get(key)
    try:
        return manager.store.archive.thread(key, uid, before)
    except KeyError:
        raise HTTPException(404, "Suhbat topilmadi.") from None


@router.delete("/chats/{uid}/followup")
async def cancel_followup(request: Request, key: str, uid: int = Path(gt=0, le=MAX_ID)):
    """Admin tanlagan suhbatning qayta aloqa rejasini bekor qiladi."""
    manager: Manager = request.app.state.manager
    manager.store.get(key)
    manager.store.archive.cancel(key, uid)
