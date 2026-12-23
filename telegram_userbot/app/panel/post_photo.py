"""Tanlangan maqolaning muqova rasmini tekshirish va Telegramga tayyorlash."""

import asyncio
import ipaddress
import socket
from html.parser import HTMLParser
from io import BytesIO
from urllib.parse import urljoin

import httpx
from PIL import Image, ImageOps

from app.config import log
from app.panel.news import Source

CAPTION_LIMIT = 1024
HEAD_LIMIT = 512 * 1024
IMAGE_LIMIT = 6 * 1024 * 1024
MIN_SIDE = 160
MAX_SIDE = 1600
MAX_PIXELS = 16_000_000
MAX_RATIO = 5
QUALITY = 88
REQUEST_TIMEOUT = 5
PHOTO_TIMEOUT = 18
REDIRECTS = 3
MAX_CANDIDATES = 3
IMAGE_KEYS = ("og:image:secure_url", "og:image", "og:image:url", "twitter:image", "twitter:image:src")


class _Metadata(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.images: dict[str, str] = {}

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        """Maqola muallifi ko‘rsatgan muqova manzillarini ajratadi."""
        if tag != "meta":
            return
        fields = dict(attrs)
        key = (fields.get("property") or fields.get("name") or "").lower()
        content = fields.get("content")
        if content and key in IMAGE_KEYS:
            self.images.setdefault(key, content.strip())


async def _public_url(url: httpx.URL) -> httpx.URL:
    if url.scheme != "https" or url.port not in (None, 443) or url.userinfo or not url.host:
        raise ValueError("HTTPS")
    addresses = await asyncio.get_running_loop().getaddrinfo(
        url.host, 443, type=socket.SOCK_STREAM, family=socket.AF_INET)
    for _, _, _, _, address in addresses:
        ip = ipaddress.ip_address(address[0])
        if ip.is_global and not ip.is_multicast:
            # Connect to the checked IP, retaining the original TLS identity.
            return url.copy_with(host=str(ip))
    raise ValueError("IP")


async def _fetch(client: httpx.AsyncClient, address: str, *, page: bool) -> tuple[str, bytes]:
    url = httpx.URL(address)
    limit = HEAD_LIMIT if page else IMAGE_LIMIT
    for _ in range(REDIRECTS + 1):
        pinned = await _public_url(url)
        host = url.raw_host.decode("ascii")
        headers = {"Host": host, "Accept-Encoding": "identity", "User-Agent": "Muloqot/1.0 (Telegram news)",
                   "Accept": "text/html" if page else "image/jpeg,image/png,image/webp"}
        async with client.stream("GET", pinned, headers=headers, extensions={"sni_hostname": host}) as res:
            if res.is_redirect:
                url = url.join(res.headers["location"])
                continue
            res.raise_for_status()
            mime = res.headers.get("content-type", "").partition(";")[0].lower()
            if not mime.startswith("text/html" if page else "image/"):
                raise ValueError("MIME")
            data = bytearray()
            async for chunk in res.aiter_bytes():
                if not page and len(data) + len(chunk) > limit:
                    raise ValueError("Size")
                data.extend(chunk[:limit - len(data)])
                if page and (len(data) >= limit or b"</head>" in data):
                    break
            return str(url), bytes(data)
    raise ValueError("Redirect")


def _jpeg(raw: bytes) -> BytesIO:
    with Image.open(BytesIO(raw), formats=("JPEG", "PNG", "WEBP")) as image:
        if (min(image.size) < MIN_SIDE or max(image.size) > MAX_RATIO * min(image.size)
                or image.width * image.height > MAX_PIXELS or getattr(image, "is_animated", False)):
            raise ValueError("Image")
        image.thumbnail((MAX_SIDE, MAX_SIDE), Image.Resampling.LANCZOS)
        frame = ImageOps.exif_transpose(image).convert("RGBA")
        clean = Image.new("RGB", frame.size, "white")
        clean.paste(frame, mask=frame.getchannel("A"))
        result = BytesIO()
        clean.save(result, format="JPEG", quality=QUALITY)
        result.name = "news.jpg"
        result.seek(0)
        return result


async def _candidates(client: httpx.AsyncClient, source: Source) -> list[str]:
    images = []
    try:
        async with asyncio.timeout(REQUEST_TIMEOUT):
            base, html = await _fetch(client, source.url, page=True)
        metadata = _Metadata()
        metadata.feed(html.decode("utf-8", errors="replace"))
        images = [urljoin(base, metadata.images[key]) for key in IMAGE_KEYS if key in metadata.images]
    except (httpx.HTTPError, OSError, ValueError, KeyError, httpx.InvalidURL):
        pass
    if source.image:
        images.append(source.image)
    return list(dict.fromkeys(images))[:MAX_CANDIDATES]


async def find(source: Source, caption: str) -> BytesIO | None:
    """Manba rasmini oladi, mos kelmasa matnli postga qaytadi."""
    if len(caption.encode("utf-16-le")) // 2 > CAPTION_LIMIT:
        return None
    limits = httpx.Limits(max_keepalive_connections=0)
    try:
        async with asyncio.timeout(PHOTO_TIMEOUT), httpx.AsyncClient(
                timeout=REQUEST_TIMEOUT, trust_env=False, limits=limits) as client:
            for address in await _candidates(client, source):
                try:
                    _, raw = await _fetch(client, address, page=False)
                    return await asyncio.to_thread(_jpeg, raw)
                except (httpx.HTTPError, OSError, ValueError, KeyError, httpx.InvalidURL,
                        Image.DecompressionBombError, SyntaxError):
                    continue
    except Exception as exc:
        log.warning("Post rasmi olinmadi: %s", type(exc).__name__)
    return None
