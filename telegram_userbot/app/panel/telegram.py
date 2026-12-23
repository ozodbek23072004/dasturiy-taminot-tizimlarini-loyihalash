"""Telegram ulanish jarayoni va qayta ishga tushganda sessiyalarni tiklash."""

import asyncio
import re
import secrets
import time
from contextlib import suppress
from dataclasses import dataclass
from datetime import datetime
from uuid import uuid4

from cryptography.fernet import InvalidToken
from fastapi import HTTPException
from telethon import TelegramClient, errors
from telethon.sessions import StringSession

from app.config import Settings, log
from app.panel.excel import Exports
from app.panel.models import Phone, Profile, Project, Save
from app.panel.store import Store
from app.panel.worker import Engine, Worker

CODE_TTL = 300
SETUP_TTL = 1800
NETWORK_TIMEOUT = 25
MAX_ATTEMPTS = 5
RETRY_SECONDS = 60
RECONNECT = "Telegram sessiyasi eskirgan. Raqamni qayta ulang."
OFFLINE = "Telegramga ulanib bo‘lmadi. Ulanish avtomatik takrorlanadi."


@dataclass
class Pending:
    """Vaqtinchalik login. Kod va parol saqlanmaydi."""

    client: TelegramClient
    phone: str
    project: str | None
    expires: float
    password: bool = False
    account: int | None = None
    attempts: int = 0


async def _disconnect(client: TelegramClient, revoke: bool = False) -> bool:
    revoked = False
    try:
        if revoke and client.is_connected():
            revoked = await asyncio.wait_for(client.log_out(), NETWORK_TIMEOUT)
    except Exception as exc:
        log.warning("Telegram chiqish xatosi: %s", type(exc).__name__)
    finally:
        with suppress(Exception):
            await client.disconnect()
    return revoked


class Manager:
    """Boshqaruv amallari ketma-ket, turli loyihalardagi suhbatlar parallel."""

    def __init__(self, store: Store, settings: Settings) -> None:
        self.store = store
        self.settings = settings
        self.engine = Engine(store, settings)
        self.exports = Exports(store.folder, store.leads, self.engine.zone)
        self.workers: dict[str, Worker] = {}
        self.problems: dict[str, str] = {}
        self.pending: dict[str, Pending] = {}
        self.lock = asyncio.Lock()

    def _client(self, session: str = "") -> TelegramClient:
        return TelegramClient(StringSession(session), self.settings.api_id,
                              self.settings.api_hash, flood_sleep_threshold=0,
                              connection_retries=2, device_model="Telegram AI Panel")

    def ready(self) -> bool:
        """Haqiqiy provayder va Telegram sozlamalarini tekshiradi."""
        s = self.settings
        return bool(s.api_id and s.api_hash and s.ai_keys and s.ai_provider == "openai")

    def snapshot(self, p: Project) -> dict:
        """Boshqaruv uchun dolzarb holatni qaytaradi."""
        worker = self.workers.get(p.id)
        online = bool(worker and worker.client.is_connected())
        state = "active" if online else "offline" if p.enabled else "paused"
        warning = self.problems.get(p.id, worker.warning if worker else "")
        reports = self.engine.reports
        warnings = [warning]
        if worker and worker.capture_failed:
            warnings.append("Ayrim murojaatlar saqlanmadi. Serverdagi bo‘sh joy va jurnalni tekshiring.")
        if p.id in reports.failed:
            warnings.append("Hisobot yuborilmadi. Direktor akkauntini tekshiring. Qayta uriniladi.")
        if p.id in self.exports.failed:
            warnings.append("Excel yangilanmadi. Serverdagi bo‘sh joy va fayl ruxsatlarini tekshiring.")
        return dict(p.model_dump(), status=state, warning=" ".join(filter(None, warnings)),
                    reconnect=warning == RECONNECT, director=reports.director(p.id),
                    leads=sum(self.store.leads.counts(p.id).values()))

    def _pending(self, token: str) -> Pending:
        item = self.pending.get(token)
        if not item or item.expires <= time.monotonic():
            raise HTTPException(410, "Ulash vaqti tugadi. Telefon raqamidan qayta boshlang.")
        return item

    async def begin(self, data: Phone) -> str:
        """Yangi yoki qayta ulanadigan akkauntga kod so‘raydi."""
        if not self.ready():
            raise HTTPException(409, "Avval serverdagi Telegram va AI sozlamalarini tekshiring.")
        if data.project is not None and self.store.get(data.project).phone != data.phone:
            raise HTTPException(409, "Ushbu loyiha raqamini kiriting.")
        if any(p.phone == data.phone and p.id != data.project for p in self.store.projects()):
            raise HTTPException(409, "Raqam boshqa loyihada ishlatilmoqda.")
        for token, item in list(self.pending.items()):
            if item.phone == data.phone:
                await self.cancel(token)
        client = self._client()
        try:
            async with asyncio.timeout(NETWORK_TIMEOUT):
                await client.connect()
                await client.send_code_request(data.phone)
        except BaseException:
            await _disconnect(client)
            raise
        token = secrets.token_urlsafe()
        self.pending[token] = Pending(client, data.phone, data.project, time.monotonic() + CODE_TTL)
        return token

    async def verify(self, token: str, value: str) -> dict:
        """Telegram kodi, kerak bo‘lsa ikki bosqichli parol bilan tasdiqlaydi."""
        item = self._pending(token)
        if item.account:
            return {"step": "profile"}
        if item.attempts >= MAX_ATTEMPTS:
            await self.cancel(token)
            raise HTTPException(410, "Urinishlar tugadi. Raqamni qayta kiriting.")
        item.attempts += 1
        try:
            async with asyncio.timeout(NETWORK_TIMEOUT):
                if item.password:
                    me = await item.client.sign_in(password=value)
                elif re.fullmatch("[0-9]{4,8}", value):
                    me = await item.client.sign_in(phone=item.phone, code=value)
                else:
                    raise HTTPException(400, "Telegram kodini raqamlarda kiriting.")
        except errors.SessionPasswordNeededError:
            item.password = True
            return {"step": "password"}
        except (errors.PhoneCodeInvalidError, errors.PasswordHashInvalidError):
            raise HTTPException(400, "Kod yoki parol noto‘g‘ri. Qayta kiriting.") from None
        except errors.PhoneCodeExpiredError:
            await self.cancel(token)
            raise HTTPException(410, "Kod eskirgan. Yangi kod so‘rang.") from None
        item.account = me.id
        item.expires = time.monotonic() + SETUP_TTL
        if item.project:
            return await self._replace(token, item)
        if me.id in self.engine.accounts:
            await self.cancel(token)
            raise HTTPException(409, "Akkaunt boshqa loyihaga ulangan.")
        return {"step": "profile", "name": (me.first_name or "")[:64]}

    async def _replace(self, token: str, item: Pending) -> dict:
        project = self.store.get(item.project)
        if item.account != project.account:
            await self.cancel(token)
            raise HTTPException(409, "Telegram akkaunti mos kelmadi.")
        await self._stop(project.id)
        self._attach(token, project, None)
        return {"step": "done"}

    def _attach(self, token: str, project: Project, chunks: list[str] | None) -> None:
        item = self._pending(token)
        project.enabled = True
        self.store.save(project, chunks, item.client.session.save())
        del self.pending[token]
        self.engine.accounts.add(project.account)
        self.workers[project.id] = Worker(project.id, item.client, self.engine)
        self.problems.pop(project.id, None)

    def create(self, token: str, data: Save, chunks: list[str] | None) -> None:
        """Tasdiqlangan sessiyani loyiha bilan birga saqlaydi va ishga tushiradi."""
        item = self._pending(token)
        if not item.account or item.project:
            raise HTTPException(409, "Avval Telegram raqamini tasdiqlang.")
        if item.account in self.engine.accounts:
            raise HTTPException(409, "Bu akkaunt allaqachon ulangan.")
        project = Project(id=uuid4().hex, phone=item.phone, account=item.account,
                          filename=data.file.name if data.file else "",
                          **data.model_dump(include=set(Profile.model_fields)))
        self._attach(token, project, chunks)

    async def cancel(self, token: str) -> None:
        """Yakunlanmagan ulanishni yopadi."""
        item = self.pending.pop(token, None)
        if item:
            await _disconnect(item.client, revoke=bool(item.account))

    async def _stop(self, key: str) -> None:
        worker = self.workers.pop(key, None)
        if worker:
            await worker.stop()
        self.problems.pop(key, None)

    async def switch(self, key: str, enabled: bool) -> None:
        """Pauzani saqlaydi, ishga tushirganda eski sessiyani tekshiradi."""
        project = self.store.get(key)
        await self._stop(key)
        project.enabled = enabled
        self.store.save(project)
        if enabled:
            await self._start(project)

    async def _start(self, project: Project) -> None:
        key = project.id
        if not self.ready():
            self.problems[key] = "Server sozlamalarini tekshiring."
            return
        client = None
        try:
            client = self._client(self.store.session(key))
            async with asyncio.timeout(NETWORK_TIMEOUT):
                await client.connect()
                me = await client.get_me()
            if not me or me.id != project.account:
                self.problems[key] = RECONNECT
                return
            self.workers[key] = Worker(key, client, self.engine)
            self.problems.pop(key, None)
        except (errors.UnauthorizedError, errors.AuthKeyError, InvalidToken):
            self.problems[key] = RECONNECT
        except Exception as exc:
            self.problems[key] = OFFLINE
            log.warning("Telegram %s: %s", key, type(exc).__name__)
        finally:
            if client and key not in self.workers:
                await _disconnect(client)

    async def delete(self, key: str) -> bool:
        """Sessiyani Telegramda bekor qilishga urinadi va mahalliy loyihani o‘chiradi."""
        project = self.store.get(key)
        worker = self.workers.get(key)
        if worker:
            worker.active = False
            async with worker.report_lock, worker.commands.lock:
                return await self._remove(project, worker.client)
        return await self._remove(project, None)

    async def _remove(self, project: Project, client: TelegramClient | None) -> bool:
        key = project.id
        self.workers.pop(key, None)
        revoked = False
        try:
            if not client:
                client = self._client(self.store.session(key))
            if not client.is_connected():
                await asyncio.wait_for(client.connect(), NETWORK_TIMEOUT)
            revoked = await _disconnect(client, revoke=True)
        except Exception as exc:
            log.warning("Sessiya bekor qilinmadi: %s", type(exc).__name__)
            if client:
                await _disconnect(client)
        self.problems.pop(key, None)
        self.engine.accounts.discard(project.account)
        self.exports.path(key).unlink(missing_ok=True)
        self.exports.failed.discard(key)
        self.engine.reports.failed.discard(key)
        self.store.delete(key)
        return revoked

    async def _report(self, worker: Worker) -> None:
        async with worker.report_lock:
            if not worker.active or not worker.client.is_connected():
                return
            try:
                project = self.store.get(worker.key)
                await self.engine.reports.deliver(project.id, project.name, worker.client,
                                                  datetime.now(self.engine.zone))
            except Exception as exc:
                self.engine.reports.failed.add(worker.key)
                log.warning("Hisobot %s: %s", worker.key, type(exc).__name__)

    async def _followups(self, worker: Worker) -> None:
        try:
            await worker.delivery.deliver_due(datetime.now(self.engine.zone))
        except Exception as exc:
            worker.warning = "Qayta aloqa navbatini tekshirib bo‘lmadi."
            log.warning("Qayta aloqa %s: %s", worker.key, type(exc).__name__)

    async def _posts(self, worker: Worker) -> None:
        try:
            await self.store.plans.run(worker, datetime.now(self.engine.zone))
        except Exception as exc:
            log.warning("Kanal jadvali %s: %s", worker.key, type(exc).__name__)

    async def post_loop(self) -> None:
        """Faol kanallarning kunlik avtopost vaqtlarini tekshiradi."""
        while True:
            await asyncio.gather(*(self._posts(w) for w in self.workers.values()))
            await asyncio.sleep(RETRY_SECONDS)

    async def followup_loop(self) -> None:
        """Faol loyihalar uchun muddati kelgan qayta aloqalarni ishga tushiradi."""
        while True:
            await asyncio.gather(*(self._followups(w) for w in self.workers.values()))
            await asyncio.sleep(RETRY_SECONDS)

    async def report_loop(self) -> None:
        """Faol loyihalarning hisobot muddatlarini tekshiradi."""
        while True:
            await asyncio.gather(*(self._report(w) for w in self.workers.values()))
            await asyncio.sleep(RETRY_SECONDS)

    async def maintain(self) -> None:
        """Uzilgan sessiyalarni tiklaydi va eskirgan loginlarni tozalaydi."""
        while True:
            async with self.lock:
                for token, item in list(self.pending.items()):
                    if item.expires <= time.monotonic():
                        await self.cancel(token)
            for p in self.store.projects():
                async with self.lock:
                    worker = self.workers.get(p.id)
                    if worker and worker.client.is_connected():
                        continue
                    if self.problems.get(p.id) != RECONNECT:
                        with suppress(KeyError):
                            current = self.store.get(p.id)
                            if current.enabled:
                                await self._stop(p.id)
                                await self._start(current)
            await asyncio.sleep(RETRY_SECONDS)

    async def close(self) -> None:
        """To‘liq to‘xtashda saqlangan sessiyalarni saqlab qoladi."""
        await asyncio.gather(*(self.cancel(token) for token in list(self.pending)),
                             *(worker.stop() for worker in self.workers.values()))
        await self.exports.flush()
        await self.engine.provider.close()
        self.store.db.close()
