"""Mijozga ko‘rsatish mumkin bo‘lgan fayllarni qidiriladigan matnga o‘giradi."""

import base64
import csv
import json
import sqlite3
from contextlib import closing
from io import BytesIO, StringIO
from pathlib import Path
from typing import Iterable, Iterator
from zipfile import ZipFile

from openpyxl import load_workbook

from app.panel.models import Upload

MAX_BYTES = 2 * 1024 * 1024
MAX_EXPANDED = 16 * 1024 * 1024
MAX_ROWS = 20000
MAX_COLUMNS = 128
CHUNK = 1200
INVALID = "Faylni o‘qib bo‘lmadi. TXT, MD, CSV, JSON, XLSX yoki SQLite faylini tekshiring."


def _table(rows: Iterable, title: str = "") -> Iterator[str]:
    columns = None
    for index, row in enumerate(rows):
        if index > MAX_ROWS or len(row) > MAX_COLUMNS:
            raise ValueError
        values = [str(cell).strip() if cell is not None else "" for cell in row]
        if not any(values):
            continue
        if columns is None:
            columns = values
            continue
        if len(values) > len(columns):
            raise ValueError
        fields = (f"{key}: {value}" for key, value in zip(columns, values) if value)
        yield title + " | ".join(fields)


def _excel(raw: bytes) -> Iterator[str]:
    with ZipFile(BytesIO(raw)) as archive:
        if sum(item.file_size for item in archive.infolist()) > MAX_EXPANDED:
            raise ValueError
    with closing(load_workbook(BytesIO(raw), read_only=True, data_only=True, keep_links=False)) as book:
        for sheet in book:
            if (sheet.max_column or 0) > MAX_COLUMNS or (sheet.max_row or 0) > MAX_ROWS:
                raise ValueError
            yield from _table(sheet.values, sheet.title + " — ")


def _sqlite(raw: bytes) -> Iterator[str]:
    # Faqat oddiy jadvallar. SQL skript, view va virtual jadvallar bajarilmaydi.
    if not raw.startswith(b"SQLite format 3\x00"):
        raise ValueError
    with closing(sqlite3.connect(":memory:")) as db:
        db.deserialize(raw)
        db.execute("PRAGMA trusted_schema=OFF")
        db.execute("PRAGMA query_only=ON")
        db.setlimit(sqlite3.SQLITE_LIMIT_COLUMN, MAX_COLUMNS)
        for _, name, kind, *_ in db.execute("PRAGMA main.table_list"):
            if kind != "table" or name.startswith("sqlite_"):
                continue
            quoted = name.replace('"', '""')
            cursor = db.execute(f'SELECT * FROM main."{quoted}"')
            yield from _table(_with_headers(cursor), name + " — ")


def _with_headers(cursor: sqlite3.Cursor) -> Iterator:
    yield [field[0] for field in cursor.description]
    for row in cursor:
        yield [None if isinstance(value, bytes) else value for value in row]


def _read(ext: str, raw: bytes) -> Iterator[str]:
    if ext == ".xlsx":
        yield from _excel(raw)
    elif ext in {".db", ".sqlite", ".sqlite3"}:
        yield from _sqlite(raw)
    else:
        text = raw.decode("utf-8-sig")
        if "\x00" in text:
            raise ValueError
        if ext in {".txt", ".md"}:
            yield from text.splitlines()
        elif ext == ".csv":
            header = text.splitlines()[0]
            delimiter = max([",", ";", "\t"], key=header.count)
            yield from _table(csv.reader(StringIO(text), delimiter=delimiter, strict=True))
        elif ext == ".json":
            content = json.loads(text)
            if not isinstance(content, (list, dict)) or not content:
                raise ValueError
            for item in content if isinstance(content, list) else [content]:
                yield json.dumps(item, ensure_ascii=False)
        else:
            raise ValueError


def parse(file: Upload | None) -> list[str] | None:
    """Faylni to‘liq tekshiradi. Xatoda mavjud bazaga tegilmaydi."""
    if file is None:
        return None
    try:
        raw = base64.b64decode(file.data, validate=True)
        if len(raw) > MAX_BYTES:
            raise ValueError
        chunks = []
        size = 0
        for line in _read(Path(file.name).suffix.lower(), raw):
            line = line.strip()
            size += len(line)
            if size > MAX_EXPANDED:
                raise ValueError
            chunks.extend(line[i:i + CHUNK] for i in range(0, len(line), CHUNK))
            if len(chunks) > MAX_ROWS:
                raise ValueError
        if not chunks:
            raise ValueError
        return chunks
    except Exception:
        raise ValueError(INVALID) from None
