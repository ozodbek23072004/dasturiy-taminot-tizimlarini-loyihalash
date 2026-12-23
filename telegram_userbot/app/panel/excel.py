"""Loyihaning Excel nusxasini Telegram hodisalarini ushlab turmasdan yangilaydi."""

import asyncio
import os
import re
import sqlite3
from contextlib import closing, suppress
from datetime import datetime
from pathlib import Path
from tempfile import NamedTemporaryFile
from zoneinfo import ZoneInfo

from openpyxl import Workbook
from openpyxl.cell import WriteOnlyCell
from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter

from app.config import log
from app.panel.leads import LABELS, LeadBook

EXPORT_INTERVAL = 15
MIME = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
HEADINGS = ("Ism", "Telegram", "Telegram ID", "Telefon", "Sabab", "Qiziqish", "Holat",
            "Birinchi murojaat", "Oxirgi murojaat")
WIDTHS = (30, 30, 22, 21, 30, 16, 19, 23, 23)


def _cell(sheet, value: str | datetime, header: bool = False):
    if isinstance(value, str):
        value = ILLEGAL_CHARACTERS_RE.sub("", value).replace("\ufffe", "").replace("\uffff", "")
    cell = WriteOnlyCell(sheet, value=value)
    if isinstance(value, str):
        cell.data_type = "s"  # Telegramdagi ism '=' bilan boshlansa ham matn bo‘lib qoladi.
    else:
        cell.number_format = "dd.mm.yyyy hh:mm"
    if header:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="086450")
    return cell


def _workbook(folder: Path, key: str, zone: ZoneInfo) -> Path:
    book = Workbook(write_only=True)
    sheet = book.create_sheet("Lidlar")
    sheet.freeze_panes = "B2"
    for index, width in enumerate(WIDTHS, 1):
        sheet.column_dimensions[get_column_letter(index)].width = width
    sheet.append([_cell(sheet, title, True) for title in HEADINGS])
    database = (folder / "projects.db").resolve().as_uri() + "?mode=ro"
    count = 1
    with closing(sqlite3.connect(database, uri=True)) as db:
        rows = db.execute("""
            SELECT name,username,uid,phone,reason,hot_since,status,created,updated
            FROM leads WHERE project=? ORDER BY updated DESC,uid
        """, (key,))
        for name, username, uid, phone, reason, hot, status, created, updated in rows:
            dates = [datetime.fromtimestamp(ts, zone).replace(tzinfo=None) for ts in (created, updated)]
            values = (name, "@" + username if username else "", str(uid), phone, reason,
                      "Yuqori" if hot is not None else "Oddiy", LABELS[status], *dates)
            sheet.append([_cell(sheet, value) for value in values])
            count += 1
    sheet.auto_filter.ref = f"A1:I{count}"
    with NamedTemporaryFile(dir=folder, prefix=".leads-", delete=False) as temp:
        try:
            book.save(temp)
        except Exception:
            Path(temp.name).unlink(missing_ok=True)
            raise
        return Path(temp.name)


class Exports:
    """Excel nusxalarini navbat bilan yaratadi."""
    def __init__(self, folder: Path, leads: LeadBook, zone: ZoneInfo) -> None:
        self.folder, self.leads, self.zone = folder, leads, zone
        self.lock = asyncio.Lock()
        self.failed: set[str] = set()
        for orphan in folder.glob(".leads-*"):
            orphan.unlink(missing_ok=True)

    def path(self, key: str) -> Path:
        """Nusxa manzilini loyiha identifikatoridan yasaydi."""
        if not re.fullmatch(r"[a-zA-Z0-9_-]+", key):
            raise KeyError(key)
        return self.folder / f"leads-{key}.xlsx"

    async def _prepare(self, key: str) -> Path:
        job = asyncio.create_task(asyncio.to_thread(_workbook, self.folder, key, self.zone))
        try:
            return await asyncio.shield(job)
        except asyncio.CancelledError:
            # Fon oqimi yarim tayyor nusxani qoldirmasdan tugasin.
            with suppress(Exception):
                (await job).unlink(missing_ok=True)
            self.leads.dirty.add(key)
            raise

    async def refresh(self, key: str) -> Path:
        """Tayyor faylni eski nusxa o‘rniga atomar ko‘chiradi."""
        async with self.lock:
            target = self.path(key)
            if key not in self.leads.dirty and target.exists():
                return target
            self.leads.dirty.discard(key)
            try:
                temp = await self._prepare(key)
                try:
                    if not self.leads.db.execute("SELECT 1 FROM projects WHERE id=?", (key,)).fetchone():
                        raise KeyError(key)
                    os.replace(temp, target)
                finally:
                    temp.unlink(missing_ok=True)
            except KeyError:
                raise
            except Exception:
                self.failed.add(key)
                self.leads.dirty.add(key)
                raise
            self.failed.discard(key)
            return target

    async def flush(self) -> None:
        """O‘zgargan loyihalarni mustaqil ravishda eksport qiladi."""
        for key in self.leads.dirty.copy():
            try:
                await self.refresh(key)
            except Exception as exc:
                log.warning("Excel %s: %s", key, type(exc).__name__)

    async def maintain(self) -> None:
        """Yaqin vaqtdagi o‘zgarishlarni guruhlab, diskka yozadi."""
        while True:
            await self.flush()
            await asyncio.sleep(EXPORT_INTERVAL)
