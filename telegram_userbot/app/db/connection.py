"""SQLite ulanishi va tranzaksiya boshqaruvi.

Sozlamalar har bir ulanishda bir marta qo'llanadi:

- `foreign_keys` — `ON DELETE CASCADE` ishlashi uchun shart
- `journal_mode=WAL` — o'qish yozishni bloklamaydi
- `busy_timeout` — boshqa jarayon yozayotganda kutish (xato o'rniga)

**Muhim:** Python'ning `sqlite3` moduli eski rejimda `CREATE TABLE` kabi
DDL amallarini tranzaksiyaga qo'shmaydi — ular darhol saqlanib qoladi.
Shuning uchun ulanish `isolation_level=None` (autocommit) bilan ochiladi
va tranzaksiya `BEGIN`/`COMMIT` orqali qo'lda boshqariladi. Shu tufayli
migratsiya yarim yo'lda uzilsa, baza eski holatida qoladi.
"""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator


def connect(path: Path | str) -> sqlite3.Connection:
    """Bazaga ulanadi va kerakli PRAGMA'larni qo'llaydi."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)

    # `check_same_thread=False` — FastAPI ning sinxron yo'llari threadpool'da
    # ishlaydi. Ulanish ilova yasalgan thread'da ochilib, so'rov boshqa
    # thread'da bajarilishi mumkin. sqlite3 serialized rejimda xavfsiz.
    conn = sqlite3.connect(
        path, timeout=5.0, isolation_level=None, check_same_thread=False
    )
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA journal_mode = WAL")
    conn.execute("PRAGMA busy_timeout = 5000")
    return conn


@contextmanager
def transaction(conn: sqlite3.Connection) -> Iterator[sqlite3.Connection]:
    """Bitta tranzaksiya: xato bo'lsa hammasi qaytariladi.

    DDL ham, DML ham bir xil ishlaydi, chunki `BEGIN` ni o'zimiz beramiz.
    """
    conn.execute("BEGIN")
    try:
        yield conn
    except BaseException:
        conn.execute("ROLLBACK")
        raise
    else:
        conn.execute("COMMIT")
