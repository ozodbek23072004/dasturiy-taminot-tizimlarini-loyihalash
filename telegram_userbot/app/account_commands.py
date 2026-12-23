"""Har bir sessiya uchun faqat Saqlangan xabarlarda ishlaydigan buyruqlar."""

import asyncio
import logging
import secrets
import time
from collections.abc import Callable

from telethon import TelegramClient, errors, events

from app.account_actions import AccountActions, Confirmation, UsageError

log = logging.getLogger(__name__)
CONFIRM_SECONDS = 60
COMMAND_TIMEOUT = 45
TOKEN_BYTES = 4
HELP = """Telegram boshqaruvi
.tg chats [sahifa]
.tg send MANZIL Matn
.tg delete MANZIL XABAR_ID
.tg name Ism | Familiya
.tg photo — rasmga javob
.tg group Guruh nomi
.tg channel Kanal nomi
.tg contacts [sahifa]
.tg add MANZIL Ism
.tg remove MANZIL
.tg cancel — tasdiqni bekor qilish
MANZIL — @username yoki Telegram ID. Kanalga post uchun ham send ishlatiladi."""


class AccountCommands:
    """Akkaunt egasining buyruqlarini ketma-ket ishlaydi."""
    def __init__(self, client: TelegramClient, active: Callable[[], bool]) -> None:
        self.actions = AccountActions(client)
        self.active = active
        self.lock = asyncio.Lock()
        self.pending: tuple[str, float, Confirmation] | None = None
        client.add_event_handler(self.receive, events.NewMessage(
            chats="me", outgoing=True, forwards=False, pattern=r"^\.tg(?:\s|$)",
        ))

    async def receive(self, event: events.NewMessage.Event) -> None:
        """Faqat egasining o‘ziga yozgan xabarini qabul qiladi."""
        if not self.active() or not event.out or event.fwd_from or event.via_bot_id or not event.is_private:
            return
        try:
            owner = await self.actions.client.get_me(input_peer=True)
            if not owner or owner.user_id != event.chat_id or event.sender_id not in (None, event.chat_id):
                return
            async with self.lock:
                if not self.active():
                    return
                result = await self.run(event)
                if self.active():
                    await event.reply("Telegram · " + result, parse_mode=None, link_preview=False)
        except Exception as exc:
            log.warning("Telegram buyruq javobi yuborilmadi: %s", type(exc).__name__)

    async def run(self, event: events.NewMessage.Event) -> str:
        """Buyruqni bajarib, egasiga natija yoki xato qaytaradi."""
        parts = event.raw_text.split(maxsplit=2)
        command = parts[1] if len(parts) > 1 else "help"
        args = parts[2].strip() if len(parts) > 2 else ""
        try:
            async with asyncio.timeout(COMMAND_TIMEOUT):
                result = await self.dispatch(command, args, event)
            if isinstance(result, Confirmation):
                token = secrets.token_hex(TOKEN_BYTES)
                self.pending = token, time.monotonic() + CONFIRM_SECONDS, result
                return f"{result.prompt}\n{CONFIRM_SECONDS} soniya ichida yozing → .tg confirm {token}"
            return result
        except UsageError as exc:
            return str(exc)
        except errors.FloodWaitError as exc:
            return f"Telegram cheklovi. {exc.seconds} soniya kuting."
        except errors.RPCError as exc:
            return f"Telegram so‘rovni rad etdi ({type(exc).__name__}). Manzil va huquqlarni tekshiring."
        except ValueError:
            return "Manzil topilmadi. .tg chats yoki .tg contacts orqali ID ni tekshiring."
        except Exception as exc:
            log.warning("Telegram buyrug‘i: %s", type(exc).__name__)
            return "Natija noma’lum. Takrorlashdan oldin Telegramni tekshiring."

    async def dispatch(self, command: str, args: str, event: events.NewMessage.Event) -> str | Confirmation:
        """Buyruq uchun amalni tanlaydi va bir martalik tasdiqni tekshiradi."""
        if command == "confirm":
            pending, self.pending = self.pending, None
            if not pending or args != pending[0] or time.monotonic() >= pending[1]:
                raise UsageError("Tasdiq kodi xato yoki eskirgan. Buyruqni qayta yozing.")
            return await pending[2].execute()
        if command == "cancel":
            self.pending = None
            return "Tasdiq bekor qilindi."
        if command in {"chats", "contacts"}:
            return await self.actions.listing(command, args)
        if command == "send":
            return await self.actions.send(args)
        if command == "delete":
            return await self.actions.delete(args)
        if command in {"channel", "group"}:
            return await self.actions.create(command, args)
        if command == "name":
            return await self.actions.profile(args)
        if command == "photo" and not args:
            return await self.actions.photo(event)
        if command in {"add", "remove"}:
            return await self.actions.contact(command, args)
        return HELP
