"""Mahalliy vaqt bilan hisoblangan davrlar va Telegram hisobotlari."""

import asyncio
import sqlite3
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from cryptography.fernet import Fernet
from telethon import TelegramClient, errors
from telethon.tl.types import InputPeerUser, User

from app.config import log

CUTOFF = time(20)
DAY = timedelta(days=1)
WEEK = timedelta(weeks=1)
TIMEOUT = 25
DIALOG_LIMIT = 200
SCHEMA = """
CREATE TABLE IF NOT EXISTS directors (
    project TEXT PRIMARY KEY REFERENCES projects(id) ON DELETE CASCADE,
    uid INTEGER NOT NULL, label TEXT NOT NULL, peer BLOB NOT NULL, since INTEGER NOT NULL,
    retry_at INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS deliveries (
    project TEXT NOT NULL REFERENCES directors(project) ON DELETE CASCADE,
    period TEXT NOT NULL, cutoff INTEGER NOT NULL, PRIMARY KEY(project,period)
);
"""


@dataclass(frozen=True)
class Period:
    """Ikki mahalliy kechki chegara orasidagi davr."""
    label: str
    start: date
    end: date


def report_day(now: datetime) -> date:
    """Har bir hodisani u kiradigan hisobot sanasiga bog‘laydi."""
    return now.date() + DAY if now.time() >= CUTOFF else now.date()


def latest_periods(now: datetime) -> list[Period]:
    """Oxirgi yakunlangan kun, hafta va oyni topadi."""
    end = report_day(now) - DAY
    sunday = end - timedelta(days=end.isoweekday() % WEEK.days)
    month_end = (end + DAY).replace(day=1) - DAY
    return [Period("Kunlik", end - DAY, end), Period("Haftalik", sunday - WEEK, sunday),
            Period("Oylik", month_end.replace(day=1) - DAY, month_end)]


async def find_director(client: TelegramClient, address: str) -> User:
    """Shaxsiy akkauntni tekshiradi. Raqamli ID ni faqat dialoglardan qidiradi."""
    async with asyncio.timeout(TIMEOUT):
        if address.startswith("@"):
            user = await client.get_entity(address)
        else:
            dialogs = await client.get_dialogs(limit=DIALOG_LIMIT)
            user = next((d.entity for d in dialogs if d.id == int(address)), None)
    if not isinstance(user, User) or user.bot or user.deleted or not user.access_hash:
        raise ValueError("Telegram foydalanuvchisi topilmadi.")
    return user


def director_label(user: User) -> str:
    """Tasdiqlash uchun Telegramdagi ism va foydalanuvchi nomini ko‘rsatadi."""
    name = " ".join(filter(None, [user.first_name, user.last_name]))
    return f"{name} · @{user.username}" if user.username else name or str(user.id)


class Reports:
    """Loyiha bo‘yicha hisobot sozlamalari va jo‘natilgan davrlarni saqlaydi."""
    def __init__(self, db: sqlite3.Connection, cipher: Fernet, zone: ZoneInfo) -> None:
        self.db, self.cipher, self.zone = db, cipher, zone
        self.db.executescript(SCHEMA)
        self.failed: set[str] = set()

    def director(self, key: str) -> dict | None:
        """Panelga faqat tasdiqlangan ism va ID ni qaytaradi."""
        row = self.db.execute("SELECT uid,label FROM directors WHERE project=?", (key,)).fetchone()
        return dict(row) if row else None

    def configure(self, key: str, user: User | None, now: datetime) -> None:
        """Qabul qiluvchini saqlaydi yoki hisobotlarni o‘chiradi."""
        with self.db:
            if user is None:
                self.db.execute("DELETE FROM directors WHERE project=?", (key,))
            else:
                peer = self.cipher.encrypt(str(user.access_hash).encode())
                self.db.execute("""
                    INSERT INTO directors(project,uid,label,peer,since) VALUES(?,?,?,?,?)
                    ON CONFLICT(project) DO UPDATE SET uid=excluded.uid,label=excluded.label,
                    peer=excluded.peer,retry_at=0,
                    since=CASE WHEN directors.uid=excluded.uid THEN directors.since ELSE excluded.since END
                """, (key, user.id, director_label(user), peer, int(now.timestamp())))
        self.failed.discard(key)

    def _cutoff(self, day: date) -> int:
        return int(datetime.combine(day, CUTOFF, self.zone).timestamp())

    def summary(self, key: str, period: Period) -> str:
        """Mijoz ma’lumotlarini kiritmasdan davr ko‘rsatkichlarini jamlaydi."""
        start, end = self._cutoff(period.start), self._cutoff(period.end)
        incoming, replies = self.db.execute("""
            SELECT coalesce(sum(incoming),0),coalesce(sum(replies),0)
            FROM activity WHERE project=? AND day>? AND day<=?
        """, (key, period.start.isoformat(), period.end.isoformat())).fetchone()
        new, hot, pending = self.db.execute("""
            SELECT
                (SELECT count(*) FROM leads WHERE project=? AND created>=? AND created<?),
                (SELECT count(*) FROM leads WHERE project=? AND hot_since>=? AND hot_since<?),
                (SELECT count(*) FROM leads WHERE project=? AND status='new')
        """, (key, start, end, key, start, end, key)).fetchone()
        return (
            f"{period.label} hisobot · {period.start:%d.%m.%Y} {CUTOFF:%H:%M} – "
            f"{period.end:%d.%m.%Y} {CUTOFF:%H:%M}\n"
            f"Kiruvchi xabarlar — {incoming} · AI javoblari — {replies}\n"
            f"Yangi lidlar — {new} · Kuchli qiziqish bildirganlar — {hot}\n"
            f"Hozir bog‘lanish kerak — {pending}"
        )

    def _due(self, key: str, since: int, now: datetime) -> list[Period]:
        sent = dict(self.db.execute("SELECT period,cutoff FROM deliveries WHERE project=?", (key,)))
        return [period for period in latest_periods(now)
                if self._cutoff(period.end) > max(since, sent.get(period.label, 0))]

    async def deliver(self, key: str, name: str, client: TelegramClient, now: datetime) -> None:
        """Muddati kelgan davrlarni birga yuboradi va muvaffaqiyatli yetkazishni qayd etadi."""
        row = self.db.execute("SELECT * FROM directors WHERE project=?", (key,)).fetchone()
        if not row or row["retry_at"] > now.timestamp():
            return
        due = self._due(key, row["since"], now.astimezone(self.zone))
        if not due:
            return
        peer = InputPeerUser(row["uid"], int(self.cipher.decrypt(row["peer"])))
        body = "\n\n".join(self.summary(key, period) for period in due)
        try:
            async with asyncio.timeout(TIMEOUT):
                await client.send_message(peer, f"{name} · {self.zone.key}\n\n{body}",
                                          parse_mode=None, link_preview=False)
        except Exception as exc:
            self.failed.add(key)
            log.warning("Hisobot %s: %s", key, type(exc).__name__)
            if isinstance(exc, errors.FloodWaitError):
                with self.db:
                    self.db.execute("UPDATE directors SET retry_at=? WHERE project=?",
                                    (int(now.timestamp()) + exc.seconds, key))
            return
        with self.db:
            self.db.executemany("INSERT OR REPLACE INTO deliveries VALUES(?,?,?)",
                                [(key, period.label, self._cutoff(period.end)) for period in due])
        self.failed.discard(key)
