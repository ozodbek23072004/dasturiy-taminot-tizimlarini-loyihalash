"""Loyiha sozlamalari, shifrlangan Telegram sessiyalari va FTS5 qidiruvi."""

import re
import sqlite3
from pathlib import Path

from cryptography.fernet import Fernet

from app.panel.archive import Archive
from app.panel.autopost import Plans
from app.panel.leads import LeadBook
from app.panel.models import DEFAULT_PROMPT, LEGACY_PROMPT, Policy, Project

CONTEXT = 6400
MAX_TERMS = 18
SCHEMA = """
CREATE TABLE IF NOT EXISTS policy (
    id INTEGER PRIMARY KEY CHECK(id=1), prompt TEXT NOT NULL, model TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS projects (
    id TEXT PRIMARY KEY, phone TEXT UNIQUE NOT NULL, account INTEGER UNIQUE NOT NULL,
    name TEXT NOT NULL, role TEXT NOT NULL, model TEXT, enabled INTEGER NOT NULL,
    filename TEXT NOT NULL, answers INTEGER NOT NULL DEFAULT 0, session BLOB NOT NULL
);
CREATE TABLE IF NOT EXISTS ai_permissions (
    project TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    peer INTEGER NOT NULL, enabled INTEGER NOT NULL CHECK(enabled IN (0,1)),
    PRIMARY KEY(project, peer)
);
CREATE VIRTUAL TABLE IF NOT EXISTS knowledge USING fts5(project, body);
"""


def private_file(path: Path, initial: bytes) -> bytes:
    """Birinchi ishga tushirishda faqat egasi o‘qiy oladigan fayl yaratadi."""
    if not path.exists():
        path.touch(mode=0o600, exist_ok=False)
        path.write_bytes(initial)
    return path.read_bytes().strip()


class Store:
    """Bitta panel uchun SQLite ombori. Barcha yozuvlar event loop ichida."""

    def __init__(self, folder: Path, model: str) -> None:
        self.folder = folder
        self._small: dict[str, str | None] = {}
        self.cipher = Fernet(private_file(folder / "session.key", Fernet.generate_key()))
        self.db = sqlite3.connect(folder / "projects.db")
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.executescript(SCHEMA)
        self.leads = LeadBook(self.db)
        self.plans = Plans(self.db)
        self.archive = Archive(self.db, self.cipher)
        self.db.execute("PRAGMA journal_mode=WAL")
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO policy VALUES(1,?,?)",
                            (DEFAULT_PROMPT, model))
            # Faqat tahrirlanmagan eski standartni almashtiramiz.
            self.db.execute("UPDATE policy SET prompt=? WHERE id=1 AND prompt=?",
                            (DEFAULT_PROMPT, LEGACY_PROMPT))

    def ai_enabled(self, key: str, peer: int) -> bool:
        """Shaxsiy chatlar uchun standart ruxsatni va manzil istisnolarini o‘qiydi."""
        row = self.db.execute("SELECT enabled FROM ai_permissions WHERE project=? AND peer=?",
                              (key, peer)).fetchone()
        # Telethon marks groups and channels with negative IDs.
        return bool(row["enabled"]) if row else peer > 0

    def set_ai(self, key: str, peer: int, enabled: bool) -> None:
        """Ruxsatni saqlaydi va o‘chirilgan chatdagi kutilayotgan eslatmalarni bekor qiladi."""
        with self.db:
            self.db.execute("INSERT OR REPLACE INTO ai_permissions VALUES(?,?,?)",
                            (key, peer, enabled))
            if not enabled:
                self.db.execute("UPDATE channel_plans SET active=0 WHERE project=? AND peer=?", (key, peer))
                self.db.execute("DELETE FROM followups WHERE project=? AND uid=? AND state='pending'",
                                (key, peer))

    def policy(self) -> Policy:
        """Umumiy ko‘rsatmani o‘qiydi."""
        return Policy(**self.db.execute("SELECT prompt, model FROM policy").fetchone())

    def configure(self, policy: Policy) -> None:
        """Barcha loyihalar uchun ko‘rsatmani yangilaydi."""
        with self.db:
            self.db.execute("UPDATE policy SET prompt=?, model=?", (policy.prompt, policy.model))

    def projects(self) -> list[Project]:
        """Oxirgi qo‘shilgan loyiha birinchi chiqadi."""
        rows = self.db.execute("SELECT * FROM projects ORDER BY rowid DESC")
        return [Project(**row) for row in rows]

    def get(self, key: str) -> Project:
        """Mavjud bo‘lmagan loyiha uchun KeyError beradi."""
        row = self.db.execute("SELECT * FROM projects WHERE id=?", (key,)).fetchone()
        if row is None:
            raise KeyError(key)
        return Project(**row)

    def session(self, key: str) -> str:
        """Faqat Telegram ulanishi uchun sessiyani ochadi."""
        row = self.db.execute("SELECT session FROM projects WHERE id=?", (key,)).fetchone()
        return self.cipher.decrypt(row[0]).decode()

    def save(self, project: Project, chunks: list[str] | None = None, session: str | None = None) -> None:
        """Sozlamalar va bilim bazasini bitta tranzaksiyada saqlaydi."""
        secret = self.cipher.encrypt(session.encode()) if session else None
        with self.db:
            self.db.execute("""
                INSERT INTO projects(id, phone, account, name, role, model, enabled, filename, session)
                VALUES(:id,:phone,:account,:name,:role,:model,:enabled,:filename,coalesce(:secret,
                       (SELECT session FROM projects WHERE id=:id)))
                ON CONFLICT(id) DO UPDATE SET name=:name, role=:role, model=:model,
                    enabled=:enabled, filename=:filename, session=excluded.session
                """, dict(project.model_dump(), secret=secret))
            if chunks is not None:
                self.db.execute("DELETE FROM knowledge WHERE project=?", (project.id,))
                self.db.executemany("INSERT INTO knowledge VALUES(?,?)",
                                    ((project.id, line) for line in chunks))

        if chunks is not None:
            self._small.pop(project.id, None)

    def answered(self, key: str, day: str) -> None:
        """Muvaffaqiyatli yetkazilgan javobni sanaydi."""
        with self.db:
            self.db.execute("""
                INSERT INTO activity(project,day,replies) VALUES(?,?,1)
                ON CONFLICT(project,day) DO UPDATE SET replies=replies+1
            """, (key, day))
            self.db.execute("UPDATE projects SET answers=answers+1 WHERE id=?", (key,))

    def delete(self, key: str) -> None:
        """Loyihani bazasi bilan birga olib tashlaydi."""
        with self.db:
            self.db.execute("DELETE FROM knowledge WHERE project=?", (key,))
            self.db.execute("DELETE FROM projects WHERE id=?", (key,))
        self.leads.dirty.discard(key)
        self._small.pop(key, None)

    def _small_context(self, key: str, scope: str) -> str | None:
        rows = self.db.execute("SELECT body FROM knowledge WHERE knowledge MATCH ? AND project=? "
                               "ORDER BY rowid LIMIT ?", (scope, key, CONTEXT + 1))
        small = []
        length = 0
        for row in rows:
            length += len(row[0]) + 1
            if length > CONTEXT:
                return None
            small.append(row[0])
        return "\n".join(small)

    def context(self, key: str, query: str) -> str:
        """Kichik bazani to‘liq, katta bazadan mos satrlarni BM25 tartibida oladi."""
        scope = f'project:"{key}"'
        if key not in self._small:
            self._small[key] = self._small_context(key, scope)
        cached = self._small[key]
        if cached is not None:
            return cached
        terms = re.findall(r"[^\W_]{2,}", query.lower())[:MAX_TERMS]
        terms = [word[:5] if len(word) > 5 else word for word in terms]
        match = " OR ".join(f'"{word}"*' for word in dict.fromkeys(terms))
        if not match:
            return ""
        rows = self.db.execute("SELECT body FROM knowledge WHERE knowledge MATCH ? AND project=? "
                               "ORDER BY rank LIMIT 30", (f"{scope} AND body:({match})", key))
        return "\n".join(row[0] for row in rows)[:CONTEXT]
