"""SQLite adapteri, migratsiya va tranzaksiyalar uchun testlar.

Har bir test o'z vaqtinchalik bazasida ishlaydi (`tmp_path`), shuning uchun
testlar bir-biriga va haqiqiy `userbot.db` ga ta'sir qilmaydi.
"""

import sqlite3

import pytest

from app.adapters.sqlite_history import SqliteHistory
from app.db import MIGRATIONS, connect, migrate, pending, schema_version
from app.db.migrations import LATEST


@pytest.fixture
def db(tmp_path):
    history = SqliteHistory(tmp_path / "test.db", size=6)
    yield history
    history.close()


# ── migratsiyalar ────────────────────────────────────────────────────────────
def test_migrations_create_schema(tmp_path):
    conn = connect(tmp_path / "new.db")

    assert schema_version(conn) == 0
    assert migrate(conn) == list(MIGRATIONS)
    assert schema_version(conn) == LATEST
    assert pending(conn) == []


def test_migrations_are_idempotent(tmp_path):
    conn = connect(tmp_path / "new.db")
    migrate(conn)

    assert migrate(conn) == []           # ikkinchi marta hech narsa qilmaydi
    assert schema_version(conn) == LATEST


def test_migration_rolls_back_on_error(tmp_path):
    conn = connect(tmp_path / "broken.db")
    original = MIGRATIONS[1]

    try:
        MIGRATIONS[1] = ("CREATE TABLE chats (chat_id INTEGER)", "BU BUZILGAN SQL")
        with pytest.raises(sqlite3.OperationalError):
            migrate(conn)
    finally:
        MIGRATIONS[1] = original

    assert schema_version(conn) == 0
    tables = conn.execute(
        "SELECT name FROM sqlite_master WHERE type = 'table'"
    ).fetchall()
    assert [row["name"] for row in tables] == []


def test_sqlite_settings_are_applied(tmp_path):
    conn = connect(tmp_path / "pragma.db")

    assert conn.execute("PRAGMA foreign_keys").fetchone()[0] == 1
    assert conn.execute("PRAGMA journal_mode").fetchone()[0] == "wal"


# ── adapter ──────────────────────────────────────────────────────────────────
def test_append_and_get_round_trip(db):
    db.append(7, "Salom", "Salom, qalaysan?")

    assert db.get(7) == [
        {"role": "user", "content": "Salom"},
        {"role": "assistant", "content": "Salom, qalaysan?"},
    ]
    assert db.chats() == [7]


def test_window_keeps_only_last_messages(db):
    for i in range(5):
        db.append(7, f"savol {i}", f"javob {i}")

    messages = db.get(7)
    assert len(messages) == 6                    # oyna: size=6
    assert messages[-1]["content"] == "javob 4"
    assert db.message_count(7) == 6              # eskisi bazadan ham o'chgan


def test_clear_removes_chat_and_messages(db):
    db.append(7, "Salom", "Javob")
    db.clear(7)

    assert db.get(7) == []
    assert db.chats() == []
    assert db.message_count(7) == 0              # CASCADE ishladi


def test_cleanup_removes_stale_chats(db):
    db.append(7, "Salom", "Javob")
    db.append(8, "Salom", "Javob")

    assert db.cleanup(ttl_seconds=3600) == 0
    assert db.cleanup(ttl_seconds=0) == 2
    assert db.chats() == []


def test_data_survives_reconnect(tmp_path):
    path = tmp_path / "test.db"
    first = SqliteHistory(path, size=6)
    first.append(7, "Salom", "Javob")
    first.close()

    second = SqliteHistory(path, size=6)
    assert second.get(7) == [
        {"role": "user", "content": "Salom"},
        {"role": "assistant", "content": "Javob"},
    ]
    second.close()


# ── tranzaksiyalar ───────────────────────────────────────────────────────────
def test_transaction_rolls_back_on_error(db):
    db.append(7, "Salom", "Javob")

    with pytest.raises(RuntimeError):
        with db.transaction() as conn:
            conn.execute(
                "INSERT INTO messages (chat_id, role, content, created) "
                "VALUES (7, 'user', 'yarim qolgan', 0)"
            )
            raise RuntimeError("uzildi")

    assert db.message_count(7) == 2


def test_transaction_commits_on_success(db):
    with db.transaction() as conn:
        conn.execute("INSERT INTO chats (chat_id, updated) VALUES (99, 0)")

    assert db.chats() == [99]


def test_append_is_atomic(db, monkeypatch):
    """Oynani tozalashda xato bo'lsa, savol ham, javob ham yozilmaydi."""

    def boom(user_id):
        raise sqlite3.OperationalError("disk to'la")

    monkeypatch.setattr(db, "_trim", boom)

    with pytest.raises(sqlite3.OperationalError):
        db.append(7, "Salom", "Javob")

    monkeypatch.undo()
    assert db.message_count(7) == 0
    assert db.chats() == []


# ── JSON dan ko'chirish ──────────────────────────────────────────────────────
def test_import_messages_writes_in_one_transaction(tmp_path):
    path = tmp_path / "test.db"
    history = SqliteHistory(path, size=10)

    written = history.import_messages(
        [
            (7, "user", "Salom", 100.0),
            (7, "assistant", "Salom, qalaysan?", 100.0),
            (8, "user", "Ertaga reja bormi?", 200.0),
            (8, "assistant", "Hozircha yo'q.", 200.0),
        ]
    )

    assert written == 4
    assert history.chats() == [7, 8]
    assert history.message_count(8) == 2
    history.close()


def test_json_migration_script(tmp_path):
    import json

    from scripts.migrate_json_to_sqlite import read_json

    source = tmp_path / "history.json"
    source.write_text(
        json.dumps(
            {
                "chats": {
                    "11": {
                        "updated": 1700000000.0,
                        "messages": [
                            {"role": "user", "content": "Salom"},
                            {"role": "assistant", "content": "Javob"},
                            {"role": "system", "content": "e'tiborsiz"},
                        ],
                    }
                }
            }
        ),
        encoding="utf-8",
    )

    rows = read_json(source)

    assert len(rows) == 2                     # system roli tashlab ketiladi
    assert rows[0][:3] == (11, "user", "Salom")
