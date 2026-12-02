"""SQLite bazasi bilan ishlash demosi.

    python scripts/demo_db.py schema     # jadval, ustun va migratsiya versiyalari
    python scripts/demo_db.py demo       # yozish, o'qish, oynani saqlash
    python scripts/demo_db.py rollback   # tranzaksiya qaytarilishi

Demo alohida faylda ishlaydi, shuning uchun haqiqiy `userbot.db` ga
tegmaydi.
"""

from __future__ import annotations

import logging
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.adapters.sqlite_history import SqliteHistory
from app.db import MIGRATIONS, pending, schema_version

DB_PATH = Path(tempfile.gettempdir()) / "userbot_demo.db"

logging.getLogger("userbot").setLevel(logging.WARNING)


def fresh(size: int = 12) -> SqliteHistory:
    """Toza baza bilan adapter yasaydi."""
    for suffix in ("", "-wal", "-shm"):
        Path(f"{DB_PATH}{suffix}").unlink(missing_ok=True)
    return SqliteHistory(DB_PATH, size=size)


def schema() -> None:
    history = fresh()
    conn = history.conn

    print(f"BAZA: {DB_PATH.name}  (SQLite {schema_version(conn)}-versiyada)")
    print("=" * 70)
    print("Migratsiyalar:")
    for version in sorted(MIGRATIONS):
        mark = "✓" if version <= schema_version(conn) else "·"
        print(f"  {mark} v{version}: {len(MIGRATIONS[version])} ta qadam")

    print("-" * 70)
    for table in ("chats", "messages"):
        print(f"Jadval: {table}")
        for row in conn.execute(f"PRAGMA table_info({table})"):
            flag = "PK" if row["pk"] else ("NOT NULL" if row["notnull"] else "")
            print(f"   {row['name']:<9} {row['type']:<8} {flag}")
        print()

    print("Indekslar:")
    for row in conn.execute(
        "SELECT name, tbl_name FROM sqlite_master WHERE type = 'index' "
        "AND name NOT LIKE 'sqlite_%' ORDER BY name"
    ):
        print(f"   {row['name']} → {row['tbl_name']}")
    print("=" * 70)
    history.close()


def demo() -> None:
    history = fresh(size=6)
    print("Yozish va o'qish (oyna: 6 ta xabar)")
    print("=" * 70)

    for text in ("Salom", "Darslar qanday?", "Ertaga reja bormi?"):
        history.append(7, text, f"Javob: {text.lower()}")
        print(f"  append(7, {text!r}) → bazada {history.message_count(7)} ta xabar")

    print("-" * 70)
    print(f"chats()          → {history.chats()}")
    print(f"get(7)           → {len(history.get(7))} ta xabar (oyna)")
    for message in history.get(7):
        print(f"   {message['role']:<9} {message['content']}")
    print("-" * 70)
    print("Oyna to'lgach eskisi o'chadi: 3 juft = 6 xabar, oynada 6 ta qoladi.")
    print("=" * 70)
    history.close()


def rollback() -> None:
    history = fresh()
    history.append(7, "Salom", "Salom, qalaysan?")
    before = history.message_count(7)
    print("Tranzaksiya: yarim yozuv qolmasligi")
    print("=" * 70)
    print(f"  oldin: {before} ta xabar")

    try:
        with history.transaction() as conn:
            conn.execute(
                "INSERT INTO messages (chat_id, role, content, created) "
                "VALUES (7, 'user', 'yarim qolgan savol', 0)"
            )
            print("  tranzaksiya ichida: yozildi, endi xato beramiz...")
            raise RuntimeError("tarmoq uzildi")
    except RuntimeError as exc:
        print(f"  xato: {exc}")

    after = history.message_count(7)
    print(f"  keyin: {after} ta xabar")
    print("-" * 70)
    print("  Natija:", "qaytarildi ✓" if after == before else "QOLIB KETDI ✗")
    print("=" * 70)
    history.close()


def main() -> None:
    actions = {"schema": schema, "demo": demo, "rollback": rollback}
    action = sys.argv[1] if len(sys.argv) > 1 else "demo"
    if action not in actions:
        raise SystemExit(f"noma'lum amal: {action} (schema | demo | rollback)")
    actions[action]()


if __name__ == "__main__":
    main()
