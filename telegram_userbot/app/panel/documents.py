"""Ishonchsiz Telegram hujjatlari uchun cheklangan alohida jarayon."""

import resource
import sys
from io import BytesIO
from zipfile import ZipFile

MAX_MEMORY = 512 * 1024 * 1024
MAX_EXPANDED = 24 * 1024 * 1024
MAX_CPU = 8
MAX_PAGES = 80
MAX_CHARS = 24000
MAX_COLUMNS = 256
TEXT = {".txt", ".md", ".csv", ".json", ".tsv"}
DOCUMENTS = TEXT | {".pdf", ".docx", ".xlsx"}
TRUNCATED = "\n[Hujjatning faqat bosh qismi o‘qildi]"


def office(raw: bytes, ext: str):
    """Word paragraflari yoki Excel kataklarini matnga o‘giradi."""
    with ZipFile(BytesIO(raw)) as archive:
        if sum(item.file_size for item in archive.infolist()) > MAX_EXPANDED:
            raise ValueError
        if ext == ".docx":
            from defusedxml.ElementTree import fromstring
            root = fromstring(archive.read("word/document.xml"))
            for paragraph in root.iterfind(".//{*}p"):
                yield "".join(node.text or "" for node in paragraph.iterfind(".//{*}t"))
            return
    from openpyxl import load_workbook
    book = load_workbook(BytesIO(raw), read_only=True, data_only=True, keep_links=False)
    try:
        for sheet in book:
            yield sheet.title
            if (sheet.max_column or 0) > MAX_COLUMNS:
                raise ValueError
            for row in sheet.values:
                yield "\t".join("" if val is None else str(val) for val in row)
    finally:
        book.close()


def lines(raw: bytes, ext: str):
    """Fayl turiga mos ravishda matnni qismlab o‘qiydi."""
    if ext in TEXT:
        text = raw.decode("utf-8-sig")
        if "\0" in text:
            raise ValueError
        yield text
    elif ext == ".pdf":
        from pypdf import PdfReader
        doc = PdfReader(BytesIO(raw))
        if doc.is_encrypted or len(doc.pages) > MAX_PAGES:
            raise ValueError
        for page in doc.pages:
            yield page.extract_text()
    elif ext in {".docx", ".xlsx"}:
        yield from office(raw, ext)


def extract(raw: bytes, ext: str) -> str:
    """Bo‘sh satrlarni tashlab, matn hajmini chegaralaydi."""
    parts = []
    remaining = MAX_CHARS
    for line in lines(raw, ext):
        if not (line := line.strip()):
            continue
        if len(line) > remaining:
            parts.extend((line[:remaining], TRUNCATED))
            break
        parts.append(line)
        remaining -= len(line) + 1
        if remaining <= 0:
            parts.append(TRUNCATED)
            break
    return "\n".join(parts)


if __name__ == "__main__":
    resource.setrlimit(resource.RLIMIT_AS, (MAX_MEMORY, MAX_MEMORY))
    resource.setrlimit(resource.RLIMIT_CPU, (MAX_CPU, MAX_CPU))
    sys.stdout.buffer.write(extract(sys.stdin.buffer.read(), sys.argv[1]).encode())
