"""Telegramga yetkazish, direktor buyrug‘i va navbatni bajarish."""

import asyncio
from datetime import datetime
from typing import TYPE_CHECKING

from telethon import errors
from telethon.tl.types import InputPeerUser

from app.config import log
from app.panel import directives
from app.panel.archive import Contact
from app.panel.reports import TIMEOUT, find_director, report_day

if TYPE_CHECKING:
    from app.panel.worker import Worker

FAILED = "Qayta aloqa xabarini tekshiring. Suhbatlar → Rejalangan."
UNKNOWN = "Yetkazilganini tasdiqlay olmadim. Takror yuborishdan oldin chatni tekshiring."


class Delivery:
    """Loyiha nomidan yuborilgan xabarlar va vazifalarni boshqaradi."""
    def __init__(self, worker: "Worker") -> None:
        self.worker = worker
        self.engine, self.key = worker.engine, worker.key
        self.archive = self.engine.store.archive

    async def send(self, person: Contact, text: str, kind: str,
                   peer: InputPeerUser | int | None = None) -> None:
        """Telegram tasdiqlagan xabarni arxivga qo‘shadi."""
        if not self.worker.enabled(person.uid):
            return
        async with asyncio.timeout(TIMEOUT):
            result = await self.worker.client.send_message(peer or person.uid, text,
                                                           parse_mode=None, link_preview=False)
        now = datetime.now(self.engine.zone)
        self.archive.add(self.key, person, "assistant", kind, text, now, getattr(result, "id", None))
        if kind != "director":
            self.engine.store.answered(self.key, report_day(now).isoformat())
        self.worker.warning = ""

    def blocked(self, uid: int) -> bool:
        """Xizmat va boshqariladigan akkauntlarga avtomatik murojaatni cheklaydi."""
        return (not self.worker.enabled(uid) or uid in self.engine.accounts or uid in self.worker.rule.policy.ignored_ids
                or self.worker.is_director(uid))

    async def command(self, director: Contact, text: str) -> None:
        """Direktor topshirig‘ini tekshirib, natijani o‘ziga bildiradi."""
        if not directives.ADDRESS.search(text) or not self.worker.allow():
            return
        address = directives.address(text)
        if not address:
            await self.send(director, directives.HELP, "director")
            return
        try:
            body = await directives.compose(self.engine.provider, self.worker.model(),
                                            self.engine.settings.ai_timeout, text)
            if not body:
                raise ValueError
            user = await find_director(self.worker.client, address)
            if self.blocked(user.id) or (address.isdecimal() and int(address) != user.id):
                raise ValueError
        except Exception as exc:
            log.warning("Direktor %s: %s", self.key, type(exc).__name__)
            if self.worker.active and self.worker.is_director(director.uid):
                await self.send(director, directives.HELP, "director")
            return
        async with self.worker.report_lock:
            if not self.worker.enabled(director.uid) or not self.worker.is_director(director.uid) or self.blocked(user.id):
                return
            person = Contact.from_user(user.id, user)
            try:
                await self.send(person, body, "relay", InputPeerUser(user.id, user.access_hash))
                status = f"{address} (ID {user.id}) ga yuborildi.\n{body}"
            except Exception as exc:
                log.warning("Yetkazish %s: %s", self.key, type(exc).__name__)
                status = UNKNOWN
            await self.send(director, status, "director")

    async def deliver_due(self, now: datetime) -> None:
        """Har bir tayyor vazifani o‘z suhbatida bir marta bajaradi."""
        for row in self.archive.due(self.key, now):
            uid = row["uid"]
            if not self.worker.active or not self.worker.client.is_connected():
                return
            if self.blocked(uid):
                self.archive.cancel(self.key, uid)
                continue
            if self.worker.lock(uid).locked() or uid in self.worker.pending:
                continue
            if not self.worker.allow():
                return
            async with self.worker.lock(uid):
                if not self.archive.claim(self.key, uid, row["due"]):
                    continue
                person = Contact(uid, row["name"], row["username"], None)
                try:
                    await self.send(person, row["body"], "followup", self.archive.target(row))
                except errors.FloodWaitError as exc:
                    self.archive.finish(self.key, uid, "pending", int(now.timestamp()) + exc.seconds)
                    return
                except Exception as exc:
                    self.archive.finish(self.key, uid, "uncertain")
                    self.worker.warning = FAILED
                    log.warning("Qayta aloqa %s: %s", self.key, type(exc).__name__)
                else:
                    self.archive.finish(self.key, uid, "sent")
