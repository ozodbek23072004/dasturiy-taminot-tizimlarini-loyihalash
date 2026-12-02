"""Suhbat tarixi adapteri — SQLite bazasida.

Port: app.ports.HistoryStore. `MemoryHistory` va `JsonHistory` bilan bir xil
shartnomani bajaradi, shuning uchun ularni almashtirish uchun qolgan kod
o'zgarmaydi.

Ikki muhim farq bor:

- **Tranzaksiya** — savol va javob ikkita alohida yozuv. Ular bitta
  tranzaksiyada yoziladi: yarim suhbat bazada qolmaydi.
- **Migratsiya** — jadval tuzilishi versiyalangan (`app/db/migrations.py`),
  shuning uchun eski baza yangi kod bilan ham ishlayveradi.
"""

from __future__ import annotations

import time
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

import sqlite3

from app.config import log
from app.db import connect, migrate, transaction as begin


class SqliteHistory:
    """Foydalanuvchi → oxirgi xabarlar, SQLite jadvalida."""

    def __init__(self, path: Path | str, size: int = 12) -> None:
        self.path = Path(path)
        self.size = size
        self.conn = connect(self.path)
        self.applied = migrate(self.conn)
        if self.applied:
            log.info("Baza migratsiya qilindi: %s", self.applied)

    # ── tranzaksiya ──────────────────────────────────────────────────────────
    @contextmanager
    def transaction(self) -> Iterator[sqlite3.Connection]:
        """Bir nechta amalni bitta tranzaksiyaga yig'adi.

        Xato bo'lsa hamma yozuv qaytariladi (rollback), muvaffaqiyatli
        tugasa — hammasi birdan saqlanadi (commit).
        """
        with begin(self.conn):
            yield self.conn

    # ── port metodlari ───────────────────────────────────────────────────────
    def get(self, user_id: int) -> list[dict]:
        """Chat tarixini qaytaradi (oxirgi `size` ta xabar)."""
        rows = self.conn.execute(
            "SELECT role, content FROM messages WHERE chat_id = ? "
            "ORDER BY id DESC LIMIT ?",
            (user_id, self.size),
        ).fetchall()
        return [
            {"role": row["role"], "content": row["content"]}
            for row in reversed(rows)
        ]

    def append(self, user_id: int, user_text: str, assistant_text: str) -> None:
        """Suhbatga savol va javobni bitta tranzaksiyada qo'shadi."""
        now = time.time()
        with begin(self.conn):
            self.conn.execute(
                "INSERT INTO chats (chat_id, updated) VALUES (?, ?) "
                "ON CONFLICT(chat_id) DO UPDATE SET updated = excluded.updated",
                (user_id, now),
            )
            self.conn.executemany(
                "INSERT INTO messages (chat_id, role, content, created) "
                "VALUES (?, ?, ?, ?)",
                [
                    (user_id, "user", user_text, now),
                    (user_id, "assistant", assistant_text, now),
                ],
            )
            self._trim(user_id)

    def clear(self, chat_id: int) -> None:
        """Chat tarixini o'chiradi (xabarlar CASCADE bilan birga ketadi)."""
        with begin(self.conn):
            self.conn.execute("DELETE FROM chats WHERE chat_id = ?", (chat_id,))

    def chats(self) -> list[int]:
        """Tarixi bor chatlar ro'yxati."""
        rows = self.conn.execute(
            "SELECT chat_id FROM chats ORDER BY chat_id"
        ).fetchall()
        return [int(row["chat_id"]) for row in rows]

    def cleanup(self, ttl_seconds: int) -> int:
        """TTL dan eski suhbatlarni o'chiradi, tozalanganlar sonini qaytaradi."""
        with begin(self.conn):
            cursor = self.conn.execute(
                "DELETE FROM chats WHERE updated < ?", (time.time() - ttl_seconds,)
            )
        removed = cursor.rowcount
        if removed:
            log.info("Janitor: %d ta eski suhbat tozalandi", removed)
        return removed

    # ── yordamchi ────────────────────────────────────────────────────────────
    def _trim(self, user_id: int) -> None:
        """Oynadan tashqariga chiqqan eski xabarlarni o'chiradi."""
        self.conn.execute(
            "DELETE FROM messages WHERE chat_id = ? AND id NOT IN "
            "(SELECT id FROM messages WHERE chat_id = ? "
            " ORDER BY id DESC LIMIT ?)",
            (user_id, user_id, self.size),
        )

    def message_count(self, chat_id: int) -> int:
        """Chatdagi xabarlar soni (bazadan, oynadan qat'i nazar)."""
        row = self.conn.execute(
            "SELECT COUNT(*) FROM messages WHERE chat_id = ?", (chat_id,)
        ).fetchone()
        return int(row[0])

    def import_messages(self, rows: list[tuple[int, str, str, float]]) -> int:
        """Ko'p xabarni bitta tranzaksiyada yozadi (JSON dan ko'chirish uchun).

        `rows` — `(chat_id, role, content, created)` kortejlari. Xato bo'lsa
        hech biri yozilmaydi, ya'ni ko'chirish yarim yo'lda qolmaydi.
        """
        with begin(self.conn):
            for chat_id, role, content, created in rows:
                self.conn.execute(
                    "INSERT INTO chats (chat_id, updated) VALUES (?, ?) "
                    "ON CONFLICT(chat_id) DO UPDATE SET "
                    "updated = MAX(updated, excluded.updated)",
                    (chat_id, created),
                )
                self.conn.execute(
                    "INSERT INTO messages (chat_id, role, content, created) "
                    "VALUES (?, ?, ?, ?)",
                    (chat_id, role, content, created),
                )
                self._trim(chat_id)
        return len(rows)

    def close(self) -> None:
        """Ulanishni yopadi."""
        self.conn.close()

    def __len__(self) -> int:
        return len(self.chats())
