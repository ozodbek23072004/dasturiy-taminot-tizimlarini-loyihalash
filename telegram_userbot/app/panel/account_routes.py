"""Admin panelining loyiha bo‘yicha ajratilgan Telegram so‘rovlari."""

import asyncio
from datetime import datetime
from typing import Annotated, Literal

from fastapi import APIRouter, Body, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field, StringConstraints
from telethon import errors, types

from app.account_actions import MAX_MESSAGE, MAX_MESSAGE_ID, MAX_NAME, MAX_TITLE, Confirmation, UsageError
from app.account_commands import COMMAND_TIMEOUT
from app.config import log
from app.panel import research
from app.panel.autopost import MINUTES_PER_DAY, TIMEOUT
from app.panel.worker import Worker
from app.panel.account import profile_jpeg

router = APIRouter()
_PeerID = Annotated[str, StringConstraints(pattern=r"^-?[1-9][0-9]{0,18}$")]
_Address = Annotated[str, StringConstraints(pattern=r"^(@[a-zA-Z0-9_]{1,32}|-?[1-9][0-9]{0,18})$")]
_Name = Annotated[str, StringConstraints(min_length=1, max_length=MAX_NAME)]


class _Input(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class _List(_Input):
    action: Literal["chats", "contacts"]
    page: int = Field(default=1, ge=1, le=MAX_MESSAGE_ID)


class _History(_Input):
    action: Literal["messages"]
    address: _Address
    before: int = Field(default=0, ge=0, le=MAX_MESSAGE_ID)


class _Send(_Input):
    action: Literal["send"]
    peer: _PeerID
    text: str = Field(min_length=1, max_length=MAX_MESSAGE)


class _Permission(_Input):
    action: Literal["permission"]
    peer: _PeerID
    enabled: bool = Field(strict=True)


_Clock = Annotated[str, StringConstraints(pattern=r"^(?:[01][0-9]|2[0-3]):[0-5][0-9]$")]


class _Schedule(_Input):
    action: Literal["schedule", "research"]
    peer: _PeerID
    topic: str = Field(max_length=240)
    clock: _Clock | None = None
    times: list[_Clock] | None = Field(default=None, min_length=1, max_length=MINUTES_PER_DAY)
    mode: Literal["wiki", "general", "news"]
    active: bool = Field(strict=True)


class _Post(_Input):
    action: Literal["draft", "publish"]
    peer: _PeerID
    text: str = Field(min_length=1, max_length=MAX_MESSAGE)


class _Delete(_Input):
    action: Literal["delete"]
    peer: _PeerID
    message: int = Field(gt=0, le=MAX_MESSAGE_ID)


class _Create(_Input):
    action: Literal["group", "channel"]
    title: str = Field(min_length=1, max_length=MAX_TITLE)


class _Profile(_Input):
    action: Literal["profile"]


class _Rename(_Input):
    action: Literal["name"]
    first: _Name
    last: str = Field(default="", max_length=MAX_NAME)


class _Photo(_Input):
    action: Literal["photo"]
    data: str = Field(min_length=1, repr=False)


class _Add(_Input):
    action: Literal["add"]
    address: _Address
    name: _Name


class _Remove(_Input):
    action: Literal["remove"]
    peer: _PeerID


class _Confirm(_Input):
    action: Literal["confirm", "cancel"]
    token: str = Field(pattern=r"^[A-Za-z0-9_-]{32}$", repr=False)


_Operation = _Schedule | _Permission | _Post | _List | _History | _Send | _Delete | _Create | _Profile | _Rename | _Photo | _Add | _Remove | _Confirm


async def _schedule(worker: Worker, data: _Schedule) -> dict:
    peer = int(data.peer)
    plans = worker.engine.store.plans
    now = datetime.now(worker.engine.zone)
    times = data.times
    if data.clock is not None and times is None:
        times = [data.clock]
    elif not times or data.clock is not None:
        raise UsageError("Post vaqtlarini bitta ro‘yxatda kiriting.")
    if len(times) != len(set(times)):
        raise UsageError("Post vaqtlari takrorlanmasin.")
    if data.active or data.action == "research":
        if not data.topic:
            raise UsageError("Kanal mavzusini kiriting.")
    if data.action == "schedule":
        plans.save(worker.key, peer, data.topic, data.mode, times, data.active, now)
        return plans.get(worker.key, peer)
    try:
        text, _ = await research.prepare(worker, data.topic, data.mode, plans.used(worker.key, peer), now)
        return {"text": text}
    except UsageError:
        raise
    except Exception as exc:
        log.warning("Post sinovi %s: %s", worker.key, type(exc).__name__)
        raise HTTPException(502, "Qidiruv yoki AI ishlamadi. Ulanish va kalitlarni tekshiring.") from None


async def _ai_action(worker: Worker, data: _Permission | _Post | _Schedule) -> dict:
    account = worker.account
    peer = int(data.peer)
    entity = await account.actions.target(data.peer)
    if not account.available(entity) or not worker.active:
        raise UsageError("Bu suhbat mavjud emas.")
    channel = isinstance(entity, types.Channel) and entity.broadcast
    if channel and (not isinstance(data, _Permission) or data.enabled):
        if not (entity.creator or getattr(entity.admin_rights, "post_messages", False)):
            raise UsageError("Kanalda post joylash huquqi kerak.")
    if isinstance(data, _Permission):
        worker.engine.store.set_ai(worker.key, peer, data.enabled)
        worker.pending.pop(peer, None)
        return {"enabled": data.enabled}
    if not channel or not worker.enabled(peer):
        raise UsageError("Kanalni tanlang va AI postlarini yoqing.")
    if isinstance(data, _Schedule):
        return await _schedule(worker, data)
    if data.action == "publish":
        if len(data.text.encode("utf-16-le")) // 2 > MAX_MESSAGE:
            raise UsageError("Post 4096 belgidan oshmasin.")
        await worker.client.send_message(entity, data.text, parse_mode=None, link_preview=False)
        return {"notice": "Post kanalga joylandi."}
    if not worker.allow():
        raise UsageError(worker.warning)
    try:
        draft = await worker.public_text(data.text, post=True)
    except Exception as exc:
        log.warning("Post %s: %s", worker.key, type(exc).__name__)
        raise HTTPException(502, "Post tayyorlanmadi. AI sozlamalarini tekshiring.") from None
    return {"text": draft}


async def _perform(worker: Worker, data: _Operation, session: str) -> dict:
    account = worker.account
    actions = account.actions
    if isinstance(data, (_Permission, _Post, _Schedule)):
        return await _ai_action(worker, data)
    if isinstance(data, _List):
        result = await account.directory(data.action, data.page)
        for item in result["items"]:
            item["ai"] = worker.enabled(int(item["id"]))
        return result
    if isinstance(data, _History):
        result = await account.messages(data.address, data.before)
        peer = result["peer"]
        peer["ai"] = worker.enabled(int(peer["id"]))
        if peer["kind"] == "Kanal":
            peer["plan"] = worker.engine.store.plans.get(worker.key, int(peer["id"]))
            peer["web"] = bool(worker.engine.settings.tavily_key)
        return result
    if isinstance(data, _Profile):
        user = await account.client.get_me()
        if not user:
            raise UsageError("Akkauntni qayta ulang.")
        return {"first": user.first_name or "", "last": user.last_name or "", "username": user.username}
    if isinstance(data, (_Send, _Delete, _Remove)) and int(data.peer) in account.service_ids:
        raise UsageError("Telegram xizmat chatini boshqarib bo‘lmaydi.")
    if isinstance(data, _Send):
        result = await actions.send(f"{data.peer} {data.text}")
    elif isinstance(data, _Delete):
        result = await actions.delete(f"{data.peer} {data.message}")
    elif isinstance(data, _Create):
        result = await actions.create(data.action, data.title)
    elif isinstance(data, _Rename):
        result = await actions.rename(data.first, data.last)
    elif isinstance(data, _Photo):
        result = await actions.upload_photo(await asyncio.to_thread(profile_jpeg, data.data))
    elif isinstance(data, _Add):
        result = await actions.contact("add", f"{data.address} {data.name}")
    elif isinstance(data, _Remove):
        result = await actions.contact("remove", data.peer)
    else:
        result = await account.confirm(data.token, session, data.action == "confirm")
    if isinstance(result, Confirmation):
        return account.prepare(result, session)
    return {"notice": result}


@router.post("/projects/{key}/telegram")
async def _telegram(request: Request, key: str, data: Annotated[_Operation, Body(discriminator="action")]):
    state = request.app.state
    state.manager.store.get(key)
    worker = state.manager.workers.get(key)
    if not worker or not worker.active or not worker.client.is_connected():
        raise HTTPException(409, "Avval loyihani yoqing yoki Telegramni qayta ulang.")
    if worker.commands.lock.locked():
        raise HTTPException(409, "Bu akkaunt boshqa amalni bajaryapti. Biroz kuting.")
    try:
        async with worker.commands.lock, asyncio.timeout(TIMEOUT if data.action == "research" else COMMAND_TIMEOUT):
            state.access.require(request)
            return await _perform(worker, data, state.access.token)
    except UsageError as exc:
        raise HTTPException(422, str(exc)) from None
    except errors.FloodWaitError:
        raise
    except errors.RPCError as exc:
        raise HTTPException(400, f"Telegram rad etdi ({type(exc).__name__}). Manzil va ruxsatlarni tekshiring.") from None
    except (ValueError, OverflowError):
        raise HTTPException(422, "Manzil topilmadi. @username yoki ro‘yxatdagi ID ni tekshiring.") from None
    except HTTPException:
        raise
    except Exception as exc:
        log.warning("Telegram paneli %s: %s", key, type(exc).__name__)
        raise HTTPException(502, "Natija noma’lum. Takrorlashdan oldin Telegramni tekshiring.") from None
