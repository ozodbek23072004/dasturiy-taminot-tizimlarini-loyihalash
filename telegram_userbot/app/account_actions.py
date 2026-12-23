"""Telegram akkaunti uchun bir martalik amallar."""

from collections.abc import Awaitable, Callable
from dataclasses import dataclass

from telethon import TelegramClient, events, functions, types, utils

PAGE_SIZE = 20
MAX_TITLE = 128
MAX_NAME = 64
MAX_MESSAGE = 4096
MAX_MESSAGE_ID = 2**31 - 1
PREVIEW = 80


@dataclass(frozen=True)
class Confirmation:
    """Egasi tasdiqlagandan keyingina bajariladigan amal."""
    prompt: str
    execute: Callable[[], Awaitable[str]]


class UsageError(ValueError):
    """Akkaunt egasiga ko‘rsatish mumkin bo‘lgan xato."""


def split_pair(text: str, usage: str) -> tuple[str, str]:
    """Manzil va qolgan matnni ajratadi."""
    parts = text.split(maxsplit=1)
    if len(parts) != 2:
        raise UsageError(usage)
    return parts[0], parts[1]


def positive_int(text: str) -> int:
    """Sahifa yoki xabar raqamini tekshiradi."""
    if not text.isascii() or not text.isdigit() or len(text) > len(str(MAX_MESSAGE_ID)):
        raise UsageError("Musbat son kiriting.")
    value = int(text)
    if not 0 < value <= MAX_MESSAGE_ID:
        raise UsageError("Son chegaradan tashqarida.")
    return value


def label(entity: types.TypeUser | types.TypeChat) -> str:
    """Telegram ID va qisqa nomni qaytaradi."""
    name = " ".join(utils.get_display_name(entity).split())
    return f"{utils.get_peer_id(entity)} · {name[:PREVIEW]}"


class AccountActions:
    """Telegram amallarini bitta akkaunt doirasida bajaradi."""
    def __init__(self, client: TelegramClient) -> None:
        self.client = client

    async def target(self, address: str) -> types.User | types.Chat | types.Channel:
        """Manzilni Telegram obyektiga aylantiradi."""
        if address.startswith("@") and address[1:].replace("_", "").isalnum():
            entity = await self.client.get_entity(address)
        elif address.removeprefix("-").isdigit() and len(address) <= 20:
            entity = await self.client.get_entity(int(address))
            if utils.get_peer_id(entity) != int(address):
                raise UsageError("ID mos kelmadi. Chatlar ro‘yxatini tekshiring.")
        else:
            raise UsageError("Manzil uchun @username yoki Telegram ID ni kiriting.")
        if not isinstance(entity, (types.User, types.Chat, types.Channel)) or getattr(entity, "is_self", False):
            raise UsageError("Boshqa foydalanuvchi, guruh yoki kanalni tanlang.")
        return entity

    async def listing(self, command: str, args: str) -> str:
        """Suhbatlar yoki kontaktlarning bitta sahifasini chiqaradi."""
        page = positive_int(args or "1")
        entries, more = await self.directory(command, page)
        rows = [f"{kind} · {label(entity)}" for kind, entity in entries]
        if more:
            rows.append(f"Keyingi sahifa → .tg {command} {page + 1}")
        return "\n".join(rows) or "Bu sahifada yozuv yo‘q."

    async def directory(self, command: str, page: int) -> tuple[list[tuple[str, object]], bool]:
        """Telegram obyektlarini turi bilan sahifalab beradi."""
        start = (page - 1) * PAGE_SIZE
        end = start + PAGE_SIZE
        if command == "contacts":
            result = await self.client(functions.contacts.GetContactsRequest(hash=0))
            return [("Kontakt", user) for user in result.users[start:end]], len(result.users) > end
        rows = []
        index = 0
        async for dialog in self.client.iter_dialogs():
            if index >= end:
                return rows, True
            if index >= start:
                kind = "Guruh" if dialog.is_group else "Kanal" if dialog.is_channel else "Chat"
                rows.append((kind, dialog.entity))
            index += 1
        return rows, False

    async def send(self, args: str) -> str:
        """Bitta manzilga oddiy matn yuboradi."""
        address, body = split_pair(args, ".tg send MANZIL Matn")
        if len(body.encode("utf-16-le")) // 2 > MAX_MESSAGE:
            raise UsageError("Xabar juda uzun.")
        target = await self.target(address)
        message = await self.client.send_message(target, body, parse_mode=None, link_preview=False)
        return f"Yuborildi · {label(target)} · Xabar ID {message.id}"

    async def delete(self, args: str) -> Confirmation:
        """O‘chirishdan avval xabarning chatga tegishliligini tekshiradi."""
        address, number = split_pair(args, ".tg delete MANZIL XABAR_ID")
        message_id = positive_int(number)
        target = await self.target(address)
        message = await self.client.get_messages(target, ids=message_id)
        # Oddiy chatlarda delete_messages manzilni o‘zi tekshirmaydi.
        if not message or message.chat_id != utils.get_peer_id(target) or message.id != message_id:
            raise UsageError("Bu chatda bunday xabar topilmadi.")

        async def remove() -> str:
            """Tasdiqlangan yozuvni olib tashlaydi."""
            await self.client.delete_messages(target, [message_id], revoke=True)
            return "Xabarni o‘chirish so‘rovi bajarildi."

        preview = " ".join((message.raw_text or "[Media]").split())[:PREVIEW]
        return Confirmation(f"{label(target)} · #{message_id} «{preview}» hammadan o‘chirilsinmi?", remove)

    async def create(self, command: str, title: str) -> str:
        """Yopiq kanal yoki superguruh yaratadi."""
        if not title or len(title) > MAX_TITLE:
            raise UsageError(f"Nom uzunligi 1–{MAX_TITLE} belgi bo‘lsin.")
        result = await self.client(functions.channels.CreateChannelRequest(
            title=title, about="", broadcast=command == "channel", megagroup=command == "group",
        ))
        return "Yaratildi · " + label(result.chats[0])

    async def profile(self, args: str) -> str:
        """Ism va ixtiyoriy familiyani yangilaydi."""
        first, separator, last = args.partition("|")
        if not first.strip() or max(len(first.strip()), len(last.strip())) > MAX_NAME:
            raise UsageError(f".tg name Ism | Familiya (har biri {MAX_NAME} belgigacha)")
        return await self.rename(first.strip(), last.strip() if separator else None)

    async def rename(self, first: str, last: str | None) -> str:
        """Telegram profilidagi nom maydonlarini saqlaydi."""
        await self.client(functions.account.UpdateProfileRequest(
            first_name=first, last_name=last,
        ))
        return "Profil nomi yangilandi."

    async def photo(self, event: events.NewMessage.Event) -> str:
        """Telegram rasmini profilga yuklaydi."""
        source = await event.get_reply_message() if event.is_reply else event.message
        if not source or not isinstance(source.media, types.MessageMediaPhoto):
            raise UsageError("Rasmga javob qilib .tg photo yozing.")
        data = await self.client.download_media(source, file=bytes)
        if not data:
            raise UsageError("Rasm yuklanmadi.")
        return await self.upload_photo(data)

    async def upload_photo(self, data: bytes) -> str:
        """Tayyor JPEG faylni akkauntga o‘rnatadi."""
        upload = await self.client.upload_file(data, file_name="profile.jpg")
        await self.client(functions.photos.UploadProfilePhotoRequest(file=upload))
        return "Profil rasmi yangilandi."

    async def contact(self, command: str, args: str) -> str | Confirmation:
        """Kontaktni saqlaydi yoki olib tashlashni tasdiqqa qo‘yadi."""
        address, name = split_pair(args, ".tg add MANZIL Ism") if command == "add" else (args, "")
        user = await self.target(address)
        if not isinstance(user, types.User) or user.bot or user.deleted:
            raise UsageError("Faol foydalanuvchini tanlang.")
        if command == "add":
            if len(name) > MAX_NAME:
                raise UsageError(f"Ism {MAX_NAME} belgidan oshmasin.")
            await self.client(functions.contacts.AddContactRequest(
                id=user, first_name=name, last_name="", phone="", add_phone_privacy_exception=False,
            ))
            return "Kontakt saqlandi."
        if not user.contact:
            raise UsageError("Foydalanuvchi kontaktlarda yo‘q.")

        async def remove() -> str:
            """Tasdiqlangan yozuvni olib tashlaydi."""
            await self.client(functions.contacts.DeleteContactsRequest(id=[user]))
            return "Kontakt olib tashlandi."

        return Confirmation(f"{label(user)} kontaktlardan olib tashlansinmi?", remove)
