"""Shaxsiy yozishmalar va qayta aloqa navbati."""

import sqlite3
from dataclasses import dataclass
from datetime import datetime

from cryptography.fernet import Fernet
from telethon.tl.types import InputPeerUser, User

PAGE = 25
PREVIEW = 90
CONTEXT_CHARS = 16000
BATCH = 20
SCHEMA = """
CREATE TABLE IF NOT EXISTS chats (
    project TEXT REFERENCES projects(id) ON DELETE CASCADE, uid INTEGER,
    name TEXT NOT NULL, username TEXT NOT NULL, peer BLOB, latest INTEGER,
    PRIMARY KEY(project,uid)
);
CREATE INDEX IF NOT EXISTS recent_chats ON chats(project,latest DESC);
CREATE TABLE IF NOT EXISTS messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT, project TEXT NOT NULL, uid INTEGER NOT NULL,
    telegram_id INTEGER, sent_at TEXT NOT NULL, role TEXT NOT NULL, kind TEXT NOT NULL,
    body TEXT NOT NULL, UNIQUE(project,uid,role,telegram_id),
    FOREIGN KEY(project,uid) REFERENCES chats(project,uid) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS thread ON messages(project,uid,id DESC);
CREATE VIEW IF NOT EXISTS chat_history AS
    SELECT p.name AS project_name,c.name,c.username,m.uid,m.sent_at,m.role,m.kind,m.body,
           m.telegram_id,m.project,m.id
    FROM messages m JOIN chats c USING(project,uid) JOIN projects p ON p.id=m.project
    ORDER BY m.project,m.uid,m.id;
CREATE TABLE IF NOT EXISTS followups (
    project TEXT NOT NULL, uid INTEGER NOT NULL, due INTEGER NOT NULL, body TEXT NOT NULL,
    state TEXT NOT NULL DEFAULT 'pending', PRIMARY KEY(project,uid),
    FOREIGN KEY(project,uid) REFERENCES chats(project,uid) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS due_tasks ON followups(project,state,due);
CREATE TRIGGER IF NOT EXISTS close_followup AFTER UPDATE OF status ON leads
WHEN NEW.status IN ('won','lost') BEGIN
    DELETE FROM followups WHERE project=NEW.project AND uid=NEW.uid AND state='pending';
END;
"""


@dataclass(frozen=True)
class Contact:
    """Telegram suhbatidagi shaxsning aloqa ma’lumotlari."""
    uid: int
    name: str
    username: str
    access_hash: int | None

    @classmethod
    def from_user(cls, uid: int, user: User) -> "Contact":
        """Telegram profilidan arxiv yozuvini tayyorlaydi."""
        name = " ".join(filter(None, (getattr(user, "first_name", ""), getattr(user, "last_name", ""))))
        return cls(uid, name, getattr(user, "username", "") or "", getattr(user, "access_hash", None))


class Archive:
    """Har loyiha uchun xabar va vazifalarni SQLite ichida saqlaydi."""
    def __init__(self, db: sqlite3.Connection, cipher: Fernet) -> None:
        self.db, self.cipher = db, cipher
        self.db.create_function("casefold", 1, str.casefold, deterministic=True)
        self.db.executescript(SCHEMA)
        # Uzilish jo‘natish vaqtida bo‘lsa Telegram natijasi noma’lum.
        with db:
            db.execute("UPDATE followups SET state='uncertain' WHERE state='sending'")

    def add(self, key: str, person: Contact, role: str, kind: str, body: str,
            when: datetime, telegram_id: int | None = None) -> int | None:
        """Xabarni bir marta saqlab, suhbat ko‘rsatkichini yangilaydi."""
        peer = self.cipher.encrypt(str(person.access_hash).encode()) if person.access_hash else None
        with self.db:
            self.db.execute("""
                INSERT INTO chats(project,uid,name,username,peer) VALUES(?,?,?,?,?)
                ON CONFLICT(project,uid) DO UPDATE SET name=excluded.name,
                    username=excluded.username,peer=coalesce(excluded.peer,chats.peer)
            """, (key, person.uid, person.name, person.username, peer))
            result = self.db.execute("""
                INSERT INTO messages(project,uid,telegram_id,sent_at,role,kind,body)
                VALUES(?,?,?,?,?,?,?) ON CONFLICT(project,uid,role,telegram_id) DO NOTHING
            """, (key, person.uid, telegram_id, when.isoformat(timespec="seconds"), role, kind, body))
            if not result.rowcount:
                return None
            self.db.execute("UPDATE chats SET latest=? WHERE project=? AND uid=?",
                            (result.lastrowid, key, person.uid))
            return result.lastrowid

    def chats(self, key: str, query: str, offset: int, planned: bool) -> dict:
        """Ism, username va ID bo‘yicha so‘nggi suhbatlarni topadi."""
        rows = self.db.execute("""
            SELECT c.uid,c.name,c.username,m.sent_at,substr(m.body,1,?) AS preview,f.due,f.state
            FROM chats c JOIN messages m ON m.id=c.latest
            LEFT JOIN followups f ON c.project=f.project AND c.uid=f.uid
            WHERE c.project=? AND (?=0 OR f.uid IS NOT NULL)
            AND (?='' OR instr(casefold(c.name||' @'||c.username||' '||c.uid),casefold(?))>0)
            ORDER BY c.latest DESC LIMIT ? OFFSET ?
        """, (PREVIEW, key, planned, query.strip(), query.strip(), PAGE + 1, offset)).fetchall()
        return dict(items=[dict(row) for row in rows[:PAGE]], more=len(rows) > PAGE, limit=PAGE)

    def thread(self, key: str, uid: int, before: int) -> dict:
        """Tanlangan suhbatdagi xabarlar va faol rejani ko‘rsatadi."""
        chat = self.db.execute("""
            SELECT c.name,c.username,c.uid,f.due,f.state,f.body AS planned FROM chats c
            LEFT JOIN followups f USING(project,uid) WHERE c.project=? AND c.uid=?
        """, (key, uid)).fetchone()
        if not chat:
            raise KeyError(uid)
        rows = self.db.execute("""
            SELECT id,sent_at,role,kind,body FROM messages
            WHERE project=? AND uid=? AND id<? ORDER BY id DESC LIMIT ?
        """, (key, uid, before, PAGE + 1)).fetchall()
        return dict(chat=dict(chat), items=[dict(row) for row in reversed(rows[:PAGE])],
                    more=len(rows) > PAGE)

    def cancel(self, key: str, uid: int) -> None:
        """Yuborish boshlanmagan rejani yoki noaniq yetkazish belgisini olib tashlaydi."""
        with self.db:
            self.db.execute("DELETE FROM followups WHERE project=? AND uid=? AND state!='sending'",
                            (key, uid))

    def schedule(self, key: str, uid: int, when: datetime, body: str) -> bool:
        """Ochiq suhbatning yagona qayta aloqa vaqtini belgilaydi."""
        with self.db:
            result = self.db.execute("""
                INSERT INTO followups(project,uid,due,body)
                SELECT ?,?,?,? WHERE NOT EXISTS (
                    SELECT 1 FROM leads WHERE project=? AND uid=? AND status IN ('won','lost'))
                ON CONFLICT(project,uid) DO UPDATE SET due=excluded.due,body=excluded.body,state='pending'
            """, (key, uid, int(when.timestamp()), body, key, uid))
            return bool(result.rowcount)

    def due(self, key: str, now: datetime) -> list[sqlite3.Row]:
        """Muddati yetgan vazifalarni vaqt bo‘yicha oladi."""
        return self.db.execute("""
            SELECT uid,name,username,peer,due,body FROM followups JOIN chats USING(project,uid)
            WHERE project=? AND state='pending' AND due<=? ORDER BY due LIMIT ?
        """, (key, int(now.timestamp()), BATCH)).fetchall()

    def claim(self, key: str, uid: int, due: int) -> bool:
        """Vazifani faqat bitta yuboruvchi egallashiga imkon beradi."""
        with self.db:
            return bool(self.db.execute("""
                UPDATE followups SET state='sending'
                WHERE project=? AND uid=? AND due=? AND state='pending'
            """, (key, uid, due)).rowcount)

    def finish(self, key: str, uid: int, state: str, retry_at: int | None = None) -> None:
        """Natijaga ko‘ra vazifani tugatadi yoki qayta urinish vaqtini saqlaydi."""
        with self.db:
            if state == "sent":
                self.db.execute("DELETE FROM followups WHERE project=? AND uid=? AND state='sending'",
                                (key, uid))
            else:
                self.db.execute("""
                    UPDATE followups SET state=?,due=coalesce(?,due)
                    WHERE project=? AND uid=? AND state='sending'
                """, (state, retry_at, key, uid))

    def target(self, row: sqlite3.Row) -> InputPeerUser | int:
        """Sessiya yangilanganda ham Telegram ID bo‘yicha murojaat qilish uchun manzilni tiklaydi."""
        if not row["peer"]:
            return row["uid"]
        return InputPeerUser(row["uid"], int(self.cipher.decrypt(row["peer"])))


class Context:
    """Arxiv saqlanadi, AI ga faqat shu suhbatning cheklangan qismi beriladi."""

    def __init__(self, db: sqlite3.Connection, key: str, size: int, reset: bool = False) -> None:
        self.db, self.key, self.size = db, key, max(0, size)
        self.start = db.execute("SELECT coalesce(max(id),0) FROM messages").fetchone()[0] if reset else 0

    def get(self, uid: int, before: int = 2**63 - 1) -> list[dict[str, str]]:
        """Joriy xabarlargacha bo‘lgan chegaralangan kontekstni oladi."""
        rows = self.db.execute("""
            SELECT role,body FROM messages WHERE project=? AND uid=? AND id>? AND id<?
            AND kind!='director' ORDER BY id DESC LIMIT ?
        """, (self.key, uid, self.start, before, self.size))
        budget = CONTEXT_CHARS
        history = []
        for role, body in rows:
            history.append(dict(role=role, content=body[:budget]))
            budget -= len(body)
            if budget <= 0:
                break
        return history[::-1]
