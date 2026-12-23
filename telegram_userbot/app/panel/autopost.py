"""Kanal bo‘yicha kunlik avtopost navbati va bir martalik nashr."""

import asyncio
import sqlite3
from datetime import datetime, timedelta
from typing import TYPE_CHECKING
from uuid import uuid4

from telethon import types

from app.account_actions import UsageError
from app.config import log
from app.panel import post_photo, research

if TYPE_CHECKING:
    from app.panel.worker import Worker

TIMEOUT = 120
MINUTES_PER_DAY = 24 * 60
DEFAULT_TIME = "10:00"
SCHEMA = """
CREATE TABLE IF NOT EXISTS channel_plans (
    project TEXT REFERENCES projects(id) ON DELETE CASCADE, peer INTEGER,
    topic TEXT, mode TEXT, clock TEXT, active INTEGER, revision TEXT,
    starts TEXT, attempted TEXT DEFAULT '', status TEXT DEFAULT '',
    PRIMARY KEY(project,peer)
);
CREATE TABLE IF NOT EXISTS channel_slots (
    project TEXT, peer INTEGER, clock TEXT, starts TEXT, revision TEXT,
    attempted TEXT DEFAULT '', status TEXT DEFAULT '',
    PRIMARY KEY(project,peer,clock),
    FOREIGN KEY(project,peer) REFERENCES channel_plans(project,peer) ON DELETE CASCADE
);
-- Existing single-time plans keep their last attempt across the migration.
INSERT OR IGNORE INTO channel_slots(project,peer,clock,starts,revision,attempted,status)
SELECT project,peer,clock,starts,revision,attempted,status FROM channel_plans;
CREATE TABLE IF NOT EXISTS channel_sources (
    project TEXT, peer INTEGER, url TEXT, PRIMARY KEY(project,peer,url),
    FOREIGN KEY(project,peer) REFERENCES channel_plans(project,peer) ON DELETE CASCADE
);
"""


class Plans:
    """SQLite bilan birga saqlanadigan kanal jadvallari."""

    def __init__(self, db: sqlite3.Connection) -> None:
        self.db = db
        db.executescript(SCHEMA)

    def get(self, key: str, peer: int) -> dict:
        """Panel uchun mavzu, mahalliy vaqt va so‘nggi natijani qaytaradi."""
        row = self.db.execute("SELECT * FROM channel_plans WHERE project=? AND peer=?", (key, peer)).fetchone()
        if not row:
            return dict(topic="", mode="wiki", clock=DEFAULT_TIME, times=[DEFAULT_TIME],
                        active=False, status="", slots=[])
        slots = [dict(item) for item in self.db.execute("""
            SELECT clock, attempted, status FROM channel_slots
            WHERE project=? AND peer=? AND revision=? ORDER BY clock
        """, (key, peer, row["revision"]))]
        return dict(topic=row["topic"], mode=row["mode"], clock=row["clock"],
                    times=[slot["clock"] for slot in slots], slots=slots,
                    active=bool(row["active"]), status=row["status"], attempted=row["attempted"])

    def save(self, key: str, peer: int, topic: str, mode: str, clock: str | list[str],
             active: bool, now: datetime) -> None:
        """Vaqtlar bo‘yicha bugungi urinishlarni saqlab, jadvalni birga yangilaydi."""
        times = [clock] if isinstance(clock, str) else sorted(clock)
        if not times or len(set(times)) != len(times):
            raise UsageError("Har bir post uchun alohida vaqt kiriting.")
        revision = uuid4().hex
        today = now.date().isoformat()
        tomorrow = (now.date() + timedelta(days=1)).isoformat()
        minute = now.strftime("%H:%M")
        slots = [(key, peer, t, tomorrow if t < minute else today, revision) for t in times]
        with self.db:
            self.db.execute("""
                INSERT INTO channel_plans(project,peer,topic,mode,clock,active,revision,starts)
                VALUES(?,?,?,?,?,?,?,?)
                ON CONFLICT(project,peer) DO UPDATE SET topic=excluded.topic, mode=excluded.mode,
                clock=excluded.clock, active=excluded.active, revision=excluded.revision, starts=excluded.starts
            """, (key, peer, topic, mode, times[0], active, revision, slots[0][3]))
            self.db.executemany("""
                INSERT INTO channel_slots(project,peer,clock,starts,revision) VALUES(?,?,?,?,?)
                ON CONFLICT(project,peer,clock) DO UPDATE SET
                    starts=excluded.starts, revision=excluded.revision
            """, slots)
            # Keep today's removed attempts so restoring a time cannot replay it.
            self.db.execute("""
                DELETE FROM channel_slots WHERE project=? AND peer=? AND revision<>? AND attempted<?
            """, (key, peer, revision, today))

    def used(self, key: str, peer: int) -> set[str]:
        """Oldin e’lon qilingan yoki yuborish boshlangan manbalarni qaytaradi."""
        rows = self.db.execute("SELECT url FROM channel_sources WHERE project=? AND peer=?", (key, peer))
        return {row["url"] for row in rows}

    def _status(self, job: sqlite3.Row, message: str) -> bool:
        with self.db:
            changed = self.db.execute("""
                UPDATE channel_plans SET status=?
                WHERE project=? AND peer=? AND revision=? AND active=1
            """, (message, job["project"], job["peer"], job["revision"])).rowcount
            if changed:
                self.db.execute("""
                    UPDATE channel_slots SET status=? WHERE project=? AND peer=? AND clock=? AND revision=?
                """, (message, job["project"], job["peer"], job["clock"], job["revision"]))
            return bool(changed)

    def _claim(self, job: sqlite3.Row, day: str) -> bool:
        with self.db:
            claimed = self.db.execute("""
                UPDATE channel_slots SET attempted=?, status='Qidiruv boshlandi'
                WHERE project=? AND peer=? AND clock=? AND revision=? AND attempted<?
                AND EXISTS (SELECT 1 FROM channel_plans p WHERE p.project=channel_slots.project
                    AND p.peer=channel_slots.peer AND p.revision=channel_slots.revision AND p.active=1)
            """, (day, job["project"], job["peer"], job["clock"], job["revision"], day)).rowcount
            if claimed:
                self.db.execute("""
                    UPDATE channel_plans SET attempted=?, status='Qidiruv boshlandi'
                    WHERE project=? AND peer=?
                """, (day, job["project"], job["peer"]))
            return bool(claimed)

    async def run(self, worker: "Worker", now: datetime) -> None:
        """Har bir mahalliy vaqtni kuniga bir marta band qiladi."""
        day = now.date().isoformat()
        jobs = self.db.execute("""
            SELECT s.*, p.topic, p.mode FROM channel_slots s
            JOIN channel_plans p USING(project,peer,revision)
            WHERE s.project=? AND p.active=1 AND s.starts<=? AND s.attempted<? AND s.clock<=?
            ORDER BY s.clock, s.peer
        """, (worker.key, day, day, now.strftime("%H:%M"))).fetchall()
        for job in jobs:
            if not worker.enabled(job["peer"]) or not worker.client.is_connected():
                continue
            if self._claim(job, day):
                await self._publish(worker, job, now)

    async def _publish(self, worker: "Worker", job: sqlite3.Row, now: datetime) -> None:
        peer = job["peer"]
        failure = "Qidiruv yoki AI ishlamadi. Kalit va ulanishni tekshiring."
        try:
            async with asyncio.timeout(TIMEOUT):
                text, source = await research.prepare(worker, job["topic"], job["mode"],
                                                   self.used(worker.key, peer), now)
                if not worker.enabled(peer) or not self._status(job, "Maqola rasmi qidirilmoqda"):
                    return
                photo = await post_photo.find(source, text)
                failure = "Kanal yoki post joylash huquqini tekshiring."
                entity = await worker.account.actions.target(str(peer))
                if not (isinstance(entity, types.Channel) and entity.broadcast and
                        (entity.creator or getattr(entity.admin_rights, "post_messages", False))):
                    raise UsageError(failure)
                if not worker.enabled(peer) or not self._status(job, "Yuborish boshlandi. Kanalni tekshiring."):
                    return
                # A disconnect after Telegram accepts the post must not trigger a replay.
                with self.db:
                    self.db.execute("INSERT INTO channel_sources VALUES(?,?,?)", (worker.key, peer, source.url))
                failure = "Yetkazilgani noma’lum. Kanalni tekshiring."
                if photo:
                    await worker.client.send_file(entity, photo, caption=text, parse_mode=None)
                    self._status(job, "Post rasm bilan joylandi.")
                else:
                    await worker.client.send_message(entity, text, parse_mode=None, link_preview=False)
                    self._status(job, "Mos rasm olinmadi. Matn joylandi.")
        except UsageError as exc:
            self._status(job, str(exc))
        except Exception as exc:
            log.warning("Avtopost %s: %s", worker.key, type(exc).__name__)
            self._status(job, failure)
