"""`history.json` dagi suhbatlarni SQLite bazasiga ko'chirish.

    python scripts/migrate_json_to_sqlite.py                 # ko'chirish
    python scripts/migrate_json_to_sqlite.py --dry-run       # faqat sanash

Ko'chirish bitta tranzaksiyada bajariladi: xato bo'lsa baza bo'sh
qoladi va skriptni qayta ishga tushirish mumkin. Manba fayl
o'chirilmaydi — tekshirib ko'rgach o'zingiz o'chirasiz.
"""

from __future__ import annotations

import argparse
import json
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.adapters.sqlite_history import SqliteHistory
from app.config import DB_FILE, HISTORY_FILE
from app.db import schema_version

logging.getLogger("userbot").setLevel(logging.WARNING)


def read_json(path: Path) -> list[tuple[int, str, str, float]]:
    """JSON fayldan `(chat_id, role, content, created)` qatorlarini yasaydi."""
    data = json.loads(path.read_text(encoding="utf-8"))
    rows: list[tuple[int, str, str, float]] = []

    for key, chat in (data.get("chats") or {}).items():
        updated = float(chat.get("updated") or 0.0)
        for message in chat.get("messages") or []:
            role = message.get("role")
            if role not in {"user", "assistant"}:
                continue
            rows.append((int(key), role, str(message.get("content", "")), updated))
    return rows


def main() -> int:
    parser = argparse.ArgumentParser(description="JSON tarixni SQLite ga ko'chirish")
    parser.add_argument("--source", type=Path, default=HISTORY_FILE)
    parser.add_argument("--database", type=Path, default=DB_FILE)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    if not args.source.exists():
        print(f"Manba topilmadi: {args.source}")
        return 1

    rows = read_json(args.source)
    chats = len({row[0] for row in rows})
    print(f"Manba : {args.source.name} → {chats} ta chat, {len(rows)} ta xabar")

    if args.dry_run:
        print("Dry-run: hech narsa yozilmadi.")
        return 0

    history = SqliteHistory(args.database)
    print(f"Baza  : {args.database.name} (sxema v{schema_version(history.conn)})")

    written = history.import_messages(rows)
    print(f"Yozildi: {written} ta xabar, {len(history)} ta chat")
    print("Tekshirish: python scripts/demo_db.py schema")
    history.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
