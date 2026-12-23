"""Telegram fayllari diskka yozilmaydi. Faqat matn va nom arxivga tushadi."""

import asyncio
import sys
import wave
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path

from telethon import events

from app.adapters.openai_provider import OpenAIProvider
from app.config import log
from app.panel import documents

MAX_BYTES = 5 * 1024 * 1024
MAX_SECONDS = 300
RATE = 16000
SAMPLE_BYTES = 2
MAX_PROCESSES = 2
PROCESS_TIMEOUT = 15
DOWNLOAD_TIMEOUT = 30
IMAGES = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".webp": "image/webp"}
AUDIO = {".ogg": "ogg", ".oga": "ogg", ".opus": "ogg", ".mp3": "mp3", ".wav": "wav"}
UNREADABLE = "Faylni o‘qiy olmadim. Iltimos, matn qilib yuboring."
OVERSIZE = "Fayl 5 MB dan, ovoz esa 5 daqiqadan oshmasin. Iltimos, qisqartirib yuboring."


@dataclass(frozen=True)
class Content:
    """Arxiv matni va mijozning bevosita so‘rovini ajratadi."""
    kind: str
    body: str
    request: str
    error: str = ""


async def process(raw: bytes, *args: str) -> bytes:
    """Faylni vaqt chegarasi bilan alohida jarayonda qayta ishlaydi."""
    child = await asyncio.create_subprocess_exec(
        *args, stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.DEVNULL, env={"PATH": "/usr/bin:/bin", "OPENBLAS_NUM_THREADS": "1"},
    )
    try:
        async with asyncio.timeout(PROCESS_TIMEOUT):
            output, _ = await child.communicate(raw)
    finally:
        if child.returncode is None:
            child.kill()
            await child.wait()
    if child.returncode or not output:
        raise ValueError
    return output


async def audio_wav(raw: bytes, codec: str) -> bytes:
    """Ovozli xabarni bitta kanalli WAV ga o‘giradi."""
    pcm = await process(raw, "ffmpeg", "-nostdin", "-v", "error", "-protocol_whitelist", "pipe",
                        "-f", codec, "-i", "pipe:0", "-t", str(MAX_SECONDS + 1), "-vn", "-ac", "1",
                        "-ar", str(RATE), "-f", "s16le", "pipe:1")
    if len(pcm) > MAX_SECONDS * RATE * SAMPLE_BYTES:
        raise ValueError
    buffer = BytesIO()
    with wave.open(buffer, "wb") as stream:
        stream.setparams((1, SAMPLE_BYTES, RATE, 0, "NONE", ""))
        stream.writeframes(pcm)
    return buffer.getvalue()


class Reader:
    """Telegram hujjati, rasmi va ovozini suhbat matniga aylantiradi."""
    def __init__(self, provider: OpenAIProvider, timeout: float) -> None:
        self.provider, self.timeout = provider, timeout
        self.slots = asyncio.Semaphore(MAX_PROCESSES)

    async def read(self, event: events.NewMessage.Event, caption: str, model: str) -> Content:
        """Hajmni tekshiradi va fayl ochilmasa mijozga tushunarli sabab beradi."""
        file = event.file
        voice = bool(getattr(event, "voice", None))
        name = file.name or ("Ovozli xabar" if voice else "Rasm" if getattr(event, "photo", None) else "Fayl")
        ext = ".ogg" if voice else (Path(name).suffix or file.ext or "").lower()
        kind = "voice" if ext in AUDIO else "photo" if ext in IMAGES else "document"
        title = f"{caption}\n[{name}]".strip()
        if not file.size or file.size > MAX_BYTES or (getattr(file, "duration", None) or 0) > MAX_SECONDS:
            return Content(kind, title, caption, OVERSIZE)
        if ext not in documents.DOCUMENTS | IMAGES.keys() | AUDIO.keys():
            return Content(kind, title, caption, UNREADABLE)
        try:
            async with self.slots:
                raw = await asyncio.wait_for(event.download_media(bytes), DOWNLOAD_TIMEOUT)
                if not raw or len(raw) > MAX_BYTES:
                    raise ValueError
                text = await self._extract(raw, ext, model)
                if not text or text == "[EMPTY]":
                    raise ValueError
        except Exception as exc:
            log.warning("Media: %s", type(exc).__name__)
            return Content(kind, title, caption, UNREADABLE)
        request = f"{caption}\n{text}".strip() if kind == "voice" else caption
        return Content(kind, f"{title}\n{text}", request)

    async def _extract(self, raw: bytes, ext: str, model: str) -> str:
        if ext in documents.DOCUMENTS:
            result = await process(raw, sys.executable, "-I", documents.__file__, ext)
            return result.decode()
        if ext in AUDIO:
            raw = await audio_wav(raw, AUDIO[ext])
        mime = IMAGES.get(ext, "audio/wav")
        return await asyncio.wait_for(self.provider.describe(raw, mime, model), self.timeout)
