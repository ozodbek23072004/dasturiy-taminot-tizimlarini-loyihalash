"""Telegramga ulanmasdan fayllar va qayta aloqa qoidalarini sinash."""

import shutil
import subprocess
import wave
from datetime import datetime, timedelta
from io import BytesIO
from types import SimpleNamespace
from unittest.mock import AsyncMock
from zipfile import ZipFile
from zoneinfo import ZoneInfo

import pytest
from openpyxl import Workbook
from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

from app.panel import planning
from app.panel.media import MAX_BYTES, OVERSIZE, UNREADABLE, Reader, audio_wav

NOW = datetime(2026, 12, 22, 11, tzinfo=ZoneInfo("Asia/Tashkent"))


@pytest.mark.parametrize("text,expected", [
    ("Dushanba yozaman", NOW.replace(day=28, hour=10)),
    ("Payshanba kuni soat 15:30 da yozing", NOW.replace(day=24, hour=15, minute=30)),
    ("Ertaga soat 14da bog‘laning", NOW.replace(day=23, hour=14)),
    ("3 soatdan keyin eslating", NOW + timedelta(hours=3)),
    ("Dushanba ochiqmisiz?", None),
    ("Boshqa yozmang", None),
    ("Ertaga yozaman, lekin siz yozmang", None),
])
def test_schedule(text, expected):
    assert planning.local_date(text, NOW) == expected


def test_ai_date_must_be_future_and_hidden():
    assert planning.parse_answer("OK\n[REJA 2026-12-26 11:00]", NOW) == (
        "OK", NOW + timedelta(days=4), False)
    assert planning.parse_answer("OK\n[REJA 2020-12-26 10:00]", NOW) == ("OK", None, False)
    assert planning.parse_answer("OK\n[REJA BEKOR]", NOW) == ("OK", None, True)


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="FFmpeg talab qilinadi")
async def test_convert_telegram_voice():
    ogg = subprocess.check_output(["ffmpeg", "-v", "error", "-f", "lavfi", "-i",
                                   "sine=duration=0.25", "-c:a", "libopus", "-f", "ogg", "-"])
    data = await audio_wav(ogg, "ogg")
    with wave.open(BytesIO(data)) as audio:
        assert audio.getframerate() == 16000 and audio.getnchannels() == 1
        assert audio.getnframes() == 4000


def pdf_data() -> bytes:
    doc = PdfWriter()
    page = doc.add_blank_page(width=300, height=300)
    font = DictionaryObject({NameObject(key): NameObject(value) for key, value in [
        ("/Type", "/Font"), ("/Subtype", "/Type1"), ("/BaseFont", "/Helvetica")]})
    fonts = DictionaryObject({NameObject("/F1"): font})
    page[NameObject("/Resources")] = DictionaryObject({NameObject("/Font"): fonts})
    stream = DecodedStreamObject()
    stream.set_data(b"BT /F1 12 Tf 10 20 Td (Toshkent) Tj ET")
    page[NameObject("/Contents")] = stream
    buf = BytesIO()
    doc.write(buf)
    return buf.getvalue()


def document(ext: str) -> bytes:
    if ext == ".pdf":
        return pdf_data()
    buf = BytesIO()
    if ext == ".docx":
        with ZipFile(buf, "w") as archive:
            archive.writestr("word/document.xml", '<w:document xmlns:w="word"><w:body><w:p>'
                             '<w:r><w:t>Toshkent</w:t></w:r></w:p></w:body></w:document>')
    else:
        book = Workbook()
        book.active.append(["Toshkent"])
        book.save(buf)
    return buf.getvalue()


@pytest.mark.parametrize("ext", [".docx", ".xlsx", ".pdf"])
async def test_document_reader(ext):
    data = document(ext)
    event = SimpleNamespace(file=SimpleNamespace(name="test" + ext, size=len(data)),
                            download_media=AsyncMock(return_value=data))
    content = await Reader(AsyncMock(), 10).read(event, "Savol", "test")
    assert not content.error and "Toshkent" in content.body and content.request == "Savol"


async def test_bad_attachment():
    event = SimpleNamespace(file=SimpleNamespace(name="test.pdf", size=MAX_BYTES + 1),
                            download_media=AsyncMock(return_value=b"broken PDF"))
    reader = Reader(AsyncMock(), 10)
    assert (await reader.read(event, "", "test")).error == OVERSIZE
    event.download_media.assert_not_called()
    event.file.size = 10
    assert (await reader.read(event, "", "test")).error == UNREADABLE
