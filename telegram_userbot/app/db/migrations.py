"""Sxema migratsiyalari.

Migratsiya — bazani eski holatdan yangi holatga o'tkazadigan qadam. Ular
faqat oldinga ketadi va bir marta bajariladi: qaysi versiyada turganimizni
SQLite'ning o'zi `PRAGMA user_version` da saqlaydi.

Yangi jadval yoki ustun kerak bo'lsa, ro'yxat oxiriga yangi versiya
qo'shiladi — eski yozuvlar o'zgartirilmaydi. Har bir versiya bitta
tranzaksiyada bajariladi: xato bo'lsa, baza eski holatida qoladi.
"""

from __future__ import annotations

import sqlite3

from app.db.connection import transaction

# versiya → bajariladigan SQL qadamlar
MIGRATIONS: dict[int, tuple[str, ...]] = {
    1: (
        """
        CREATE TABLE chats (
            chat_id  INTEGER PRIMARY KEY,
            updated  REAL NOT NULL
        )
        """,
        """
        CREATE TABLE messages (
            id        INTEGER PRIMARY KEY AUTOINCREMENT,
            chat_id   INTEGER NOT NULL
                      REFERENCES chats(chat_id) ON DELETE CASCADE,
            role      TEXT NOT NULL CHECK (role IN ('user', 'assistant')),
            content   TEXT NOT NULL,
            created   REAL NOT NULL
        )
        """,
        "CREATE INDEX idx_messages_chat ON messages(chat_id, id)",
    ),
    2: (
        "ALTER TABLE chats ADD COLUMN title TEXT",
        "CREATE INDEX idx_chats_updated ON chats(updated)",
    ),
}

LATEST = max(MIGRATIONS)


def schema_version(conn: sqlite3.Connection) -> int:
    """Bazadagi joriy sxema versiyasi."""
    return int(conn.execute("PRAGMA user_version").fetchone()[0])


def pending(conn: sqlite3.Connection) -> list[int]:
    """Hali bajarilmagan migratsiyalar ro'yxati."""
    current = schema_version(conn)
    return sorted(version for version in MIGRATIONS if version > current)


def migrate(conn: sqlite3.Connection) -> list[int]:
    """Kutilayotgan migratsiyalarni tartib bilan bajaradi.

    Qaytaradi: shu chaqiruvda bajarilgan versiyalar. Baza allaqachon eng
    so'nggi versiyada bo'lsa — bo'sh ro'yxat (ya'ni amal takrorlanmaydi).
    """
    applied: list[int] = []
    for version in pending(conn):
        with transaction(conn):             # hammasi yoki hech narsa
            for statement in MIGRATIONS[version]:
                conn.execute(statement)
            conn.execute(f"PRAGMA user_version = {version}")
        applied.append(version)
    return applied
