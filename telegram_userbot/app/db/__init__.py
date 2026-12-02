"""Ma'lumotlar bazasi qatlami — ulanish va sxema migratsiyalari.

Bu paket faqat SQLite bilan ishlaydi va yadroga bog'lanmaydi: `app/adapters`
undan foydalanadi, `domain` esa baza borligini bilmaydi.
"""

from app.db.connection import connect, transaction
from app.db.migrations import MIGRATIONS, migrate, pending, schema_version

__all__ = [
    "MIGRATIONS",
    "connect",
    "migrate",
    "pending",
    "schema_version",
    "transaction",
]
