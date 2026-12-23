"""Loyiha ichidagi shaxsiy suhbatlar va sinov uchun yagona AI yo‘li."""

import asyncio
import sqlite3
from datetime import datetime
from weakref import WeakValueDictionary
from zoneinfo import ZoneInfo

from telethon import TelegramClient, events

from app.account_commands import AccountCommands
from app.adapters.openai_provider import OpenAIProvider
from app.config import Settings, log
from app.domain.messages import MAX_TEXT_LENGTH, BotState, ChatMessage
from app.domain.text import strip_formatting
from app.factories import build_limiter
from app.handlers import _age_seconds
from app.panel import planning, publishing
from app.panel.account import PanelAccount
from app.panel.archive import Contact, Context
from app.panel.delivery import Delivery
from app.panel.media import Content, Reader
from app.panel.conversation import build_messages
from app.panel.models import Project
from app.panel.reports import Reports, report_day
from app.panel.store import Store
from app.usecases import ReplyPolicy, ShouldReply

MAX_REPLY = 2000
MAX_BATCH_CHARS = 30000
AI_FAILURE = "Javob yuborilmadi. AI modeli, kalit va Telegram ulanishini tekshiring."


class Engine:
    """Barcha loyihalar HTTP mijozlarini bo‘lishadi, suhbatlarni esa ajratadi."""

    def __init__(self, store: Store, settings: Settings) -> None:
        self.store = store
        self.settings = settings
        self.provider = OpenAIProvider(list(settings.ai_keys), settings.ai_model,
                                       settings.ai_base_url, settings.ai_timeout)
        self.reader = Reader(self.provider, settings.ai_timeout)
        self.zone = ZoneInfo(settings.tz_name)
        self.reports = Reports(store.db, store.cipher, self.zone)
        self.accounts = {p.account for p in store.projects()}

    async def reply(self, project: Project, text: str, history: list[dict[str, str]],
                    *, plan: bool = False) -> str:
        """Yangilangan sozlamalar va faqat shu loyiha bilimlari asosida javob beradi."""
        policy = self.store.policy()
        now = datetime.now(self.zone)
        facts = self.store.context(project.id, text) if project.filename else ""
        messages = build_messages(project, policy.prompt, now, facts, history, text)
        if plan:
            messages[0]["content"] += f"\nBugun {planning.DAYS[now.weekday()]}. {planning.INSTRUCTIONS}"
        answer = await asyncio.wait_for(
            self.provider.complete(messages, model=project.model or policy.model),
            timeout=self.settings.ai_timeout,
        )
        result = strip_formatting(answer)
        if not result:
            raise ValueError("Bo‘sh javob")
        return result if plan else result[:MAX_REPLY]


class Worker:
    """Bitta Telegram akkaunti uchun mustaqil navbat, xotira va limit."""

    def __init__(self, key: str, client: TelegramClient, engine: Engine) -> None:
        self.key = key
        self.client = client
        self.engine = engine
        settings = engine.settings
        self.archive = engine.store.archive
        self.history = Context(engine.store.db, key, settings.history_size)
        self.pending: dict[int, list[tuple[int, Content]]] = {}
        self.delivery = Delivery(self)
        self.locks: WeakValueDictionary[int, asyncio.Lock] = WeakValueDictionary()
        self.report_lock = asyncio.Lock()
        self.limit = build_limiter(settings)
        self.media_limit = build_limiter(settings)
        self.rule = ShouldReply(ReplyPolicy(
            only_contacts=settings.only_contacts, max_age_seconds=settings.max_msg_age,
            reply_chance=settings.reply_chance,
            ignored_ids=settings.ignored_ids | {settings.telegram_service},
        ))
        self.warning = ""
        self.capture_failed = False
        self.active = True
        self.commands = AccountCommands(client, lambda: self.active)
        self.account = PanelAccount(self.commands.actions, settings.telegram_service)
        client.add_event_handler(self.receive, events.NewMessage(incoming=True))

    def lock(self, uid: int) -> asyncio.Lock:
        """Bitta mijoz xabarlarini ketma-ket ishlash uchun qulf qaytaradi."""
        return self.locks.setdefault(uid, asyncio.Lock())

    def model(self) -> str:
        """Loyiha yoki umumiy modelni tanlaydi."""
        store = self.engine.store
        return store.get(self.key).model or store.policy().model

    def is_director(self, uid: int) -> bool:
        """Xabar muallifini tasdiqlangan direktor ID si bilan solishtiradi."""
        director = self.engine.reports.director(self.key)
        return bool(director and director["uid"] == uid)

    def allow(self) -> bool:
        """Loyiha javob limitidan bitta urinish oladi."""
        if not self.limit.allow():
            self.warning = "Javoblar limiti tugadi. Keyingi xabarlar limit yangilangach ishlanadi."
            return False
        self.limit.record()
        return True

    def enabled(self, peer: int) -> bool:
        """Ishlayotgan loyiha va manzil ruxsatini tekshiradi."""
        return self.active and self.engine.store.ai_enabled(self.key, peer)

    async def public_text(self, text: str, *, post: bool) -> str:
        """Shaxsiy tarixsiz ommaviy matn tayyorlaydi."""
        store = self.engine.store
        messages = publishing.public_messages(store, store.get(self.key), text,
                                              datetime.now(self.engine.zone), post=post)
        answer = await asyncio.wait_for(self.engine.provider.complete(messages, model=self.model()),
                                        timeout=self.engine.settings.ai_timeout)
        result = strip_formatting(answer)
        if not result:
            raise ValueError("Bo‘sh javob")
        return result if post else result[:MAX_REPLY]

    async def _group(self, event: events.NewMessage.Event) -> None:
        peer, uid = event.chat_id, event.sender_id
        text = (event.raw_text or "").strip()
        policy = self.rule.policy
        if (not getattr(event, "is_group", False) or not peer or peer >= 0 or uid <= 0
                or not text or not self.enabled(peer) or uid in policy.ignored_ids
                or peer in policy.ignored_ids or getattr(event, "via_bot_id", None)
                or _age_seconds(event.date) > policy.max_age_seconds or not self.rule.sample()):
            return
        sender = await event.get_sender()
        if (not sender or sender.bot or getattr(sender, "deleted", False)
                or (policy.only_contacts and not sender.contact)):
            return
        async with self.lock(peer):
            if not self.enabled(peer) or not self.allow():
                return
            history = self.history
            answer = await self.public_text(text[:self.engine.settings.max_input_chars], post=False)
            if not self.enabled(peer) or history is not self.history:
                return
            await event.reply(answer, parse_mode=None, link_preview=False)
            self.engine.store.answered(self.key, report_day(datetime.now(self.engine.zone)).isoformat())

    async def receive(self, event: events.NewMessage.Event) -> None:
        """Shaxsiy xabarni qabul qilib, bitta suhbatdagi tezkor xabarlarni jamlaydi."""
        uid = event.sender_id
        if not self.active or event.out or not uid or uid in self.engine.accounts:
            return
        try:
            if not event.is_private:
                await self._group(event)
                return
            if not self.enabled(uid):
                return
            async with self.lock(uid):
                pending = await self._accept(event)
            if pending is not None:
                person, row = pending
                await self._reply_latest(person, row)
        except sqlite3.Error as exc:
            self.capture_failed = True
            log.error("Suhbat saqlanmadi %s: %s", self.key, type(exc).__name__)
        except Exception as exc:
            self.warning = AI_FAILURE
            log.warning("Loyiha %s: %s", self.key, type(exc).__name__)

    async def _accept(self, event: events.NewMessage.Event) -> tuple[Contact, int] | None:
        uid = event.sender_id
        text = (event.raw_text or "").strip()
        contact = getattr(event, "contact", None)
        media = not getattr(event, "web_preview", None) and (
            getattr(event, "document", None) or getattr(event, "photo", None)
        )
        if not text and not media and (not contact or contact.user_id != uid):
            return None
        sender = await event.get_sender()
        if not self.enabled(uid) or not sender or sender.bot or getattr(sender, "deleted", False):
            return None
        director = self.is_director(uid)
        message = ChatMessage(event.chat_id, uid, (text or "[Fayl]")[:MAX_TEXT_LENGTH], event.id,
                              is_contact=director or bool(sender.contact),
                              age_seconds=max(0, _age_seconds(event.date)))
        if not self.rule.eligible(message, BotState()):
            return None
        person = Contact.from_user(uid, sender)
        if director:
            await self._directive(event, person, text)
            return None
        if media:
            content = await self._media(event, text)
        elif text:
            content = Content("text", text, text)
        else:
            content = Content("contact", contact.phone_number, contact.phone_number)
        if not self.enabled(uid) or self.is_director(uid):
            return None
        row = self._save(event, person, content.kind, content.body)
        if row is None:
            return None
        self._record(person, content, event.id)
        if content.kind == "contact" or not self.rule.sample():
            return None
        self.pending.setdefault(uid, []).append((row, content))
        return person, row

    async def _media(self, event: events.NewMessage.Event, text: str) -> Content:
        if not self.media_limit.allow():
            self.warning = "Fayllarni o‘qish limiti tugadi."
            return Content("document", f"{text}\n[Fayl limiti tugadi]", text,
                           "Faylni hozir o‘qiy olmadim. Iltimos, keyinroq yuboring.")
        self.media_limit.record()
        return await self.engine.reader.read(event, text, self.model())

    def _save(self, event: events.NewMessage.Event, person: Contact, kind: str, body: str) -> int | None:
        now = datetime.now(self.engine.zone)
        when = event.date.astimezone(self.engine.zone) if event.date else now
        return self.archive.add(self.key, person, "user", kind, body, when, event.id if event.date else None)

    async def _directive(self, event: events.NewMessage.Event, person: Contact, text: str) -> None:
        if not text or getattr(event, "fwd_from", None) or getattr(event, "via_bot_id", None):
            return
        if getattr(event, "media", None) and not getattr(event, "web_preview", None):
            return
        if self._save(event, person, "director", text) is not None:
            await self.delivery.command(person, text)

    def _record(self, person: Contact, content: Content, event_id: int) -> None:
        now = datetime.now(self.engine.zone)
        uid, text = person.uid, content.request
        when = planning.local_date(text, now)
        if planning.declines(text):
            self.archive.cancel(self.key, uid)
        elif when:
            self.archive.schedule(self.key, uid, when, planning.reminder(text))
        try:
            message = ChatMessage(uid, uid, (text or "[Fayl]")[:MAX_TEXT_LENGTH], event_id)
            self.engine.store.leads.record(
                self.key, message, person.name, person.username,
                int(now.timestamp()), report_day(now).isoformat(), deferred=bool(when),
            )
        except Exception as exc:
            self.capture_failed = True
            log.error("Lid saqlanmadi %s: %s", self.key, type(exc).__name__)

    async def _reply_latest(self, person: Contact, row: int) -> None:
        uid = person.uid
        await asyncio.sleep(self.engine.settings.debounce)
        async with self.lock(uid):
            batch = self.pending.get(uid)
            if not self.enabled(uid) or not batch or batch[-1][0] != row:
                return
            self.pending.pop(uid)
            if self.is_director(uid) or not self.allow():
                return
            if batch[-1][1].error:
                await self.delivery.send(person, batch[-1][1].error, "error")
                return
            settings = self.engine.settings
            plain = all(item.kind == "text" for _, item in batch)
            limit = settings.max_input_chars if plain else MAX_BATCH_CHARS
            text = "\n".join(item.body for _, item in batch)[-limit:]
            request = "\n".join(item.request for _, item in batch)
            plan = all(item.kind in {"text", "voice"} for _, item in batch)
            history = self.history
            project = self.engine.store.get(self.key)
            async with self.client.action(uid, "typing"):
                result = await self.engine.reply(project, text, history.get(uid, batch[0][0]), plan=plan)
            if not self.enabled(uid) or history is not self.history or self.is_director(uid):
                return
            answer = self._apply_plan(uid, request, result, plan)
            await self.delivery.send(person, answer, "text")

    def _apply_plan(self, uid: int, request: str, result: str, plan: bool) -> str:
        now = datetime.now(self.engine.zone)
        answer, when, cancel = planning.parse_answer(result, now)
        if plan:
            if planning.declines(request) or cancel:
                self.archive.cancel(self.key, uid)
            elif when and not planning.local_date(request, now):
                self.archive.schedule(self.key, uid, when, planning.reminder(request))
        if not answer:
            raise ValueError("Bo‘sh javob")
        return answer[:MAX_REPLY]

    def reset_context(self) -> None:
        """Sozlama o‘zgarganda avvalgi ko‘rsatma bilan yaratilgan javobni bekor qiladi."""
        self.history = Context(self.engine.store.db, self.key, self.engine.settings.history_size, reset=True)
        self.warning = ""

    async def stop(self) -> None:
        """Yangi javoblarni to‘xtatadi va Telegram ulanishini yopadi."""
        self.active = False
        self.client.remove_event_handler(self.commands.receive)
        self.client.remove_event_handler(self.receive)
        async with self.report_lock, self.commands.lock:
            await self.client.disconnect()
