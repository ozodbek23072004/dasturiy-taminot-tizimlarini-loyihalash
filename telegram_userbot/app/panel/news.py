"""Kalitsiz RSS qidiruvi va yangiliklarning chop etilgan vaqtini tekshirish."""

import asyncio
import re
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from html import unescape
from urllib.parse import urlsplit
from xml.etree.ElementTree import ParseError

import httpx
from defusedxml.ElementTree import fromstring
from defusedxml.common import DefusedXmlException

from app.account_actions import UsageError

FEEDS = (
    "https://www.uzdaily.uz/en/rss/",
    "https://techcrunch.com/feed/",
    "https://feeds.bbci.co.uk/sport/rss.xml",
    *(f"https://feeds.bbci.co.uk/news/{section}/rss.xml"
      for section in ("world", "technology", "business", "health", "science_and_environment")),
)
MAX_AGE = timedelta(days=7)
FEED_TIMEOUT = 10
MAX_BYTES = 2_000_000
EXCERPT = 900
RESULTS = 6
COMMON = set("the in of for to by on from with and or new latest news updates recent developments today".split())


@dataclass(frozen=True)
class Source:
    """Qidiruv natijasi va ma’lum bo‘lsa uning nashr vaqti."""

    title: str
    url: str
    excerpt: str
    published: datetime | None = None
    image: str = ""


def published(value: str, now: datetime) -> datetime | None:
    """Sanasi noma’lum, eskirgan yoki kelajakdagi maqolalarni chetlatadi."""
    if not isinstance(value, str) or not value:
        return None
    try:
        try:
            date = datetime.fromisoformat(value)
        except ValueError:
            date = parsedate_to_datetime(value)
        if date.tzinfo is None:
            return None
        date = date.astimezone(timezone.utc)
        return date if now - MAX_AGE <= date <= now else None
    except (ValueError, TypeError, OverflowError):
        return None


def _image(item) -> str:
    for tag in ("{http://search.yahoo.com/mrss/}content", "enclosure", "{http://search.yahoo.com/mrss/}thumbnail"):
        for node in item.findall(tag):
            if node.get("type", "image/").startswith("image/") and node.get("url"):
                return node.get("url")
    return ""


def _parse(data: bytes, now: datetime) -> list[Source]:
    rows = []
    for item in fromstring(data).iterfind("channel/item"):
        date = published(item.findtext("pubDate", ""), now)
        url = item.findtext("link", "").strip()
        title = item.findtext("title", "").strip()
        if not date or not title or not url.startswith("https://"):
            continue
        if urlsplit(url).hostname == "www.bbc.co.uk":
            url = url.partition("?")[0]
        text = re.sub("<[^>]+>", " ", unescape(item.findtext("description", "")))
        rows.append(Source(title, url, " ".join(text.split())[:EXCERPT], date, _image(item)))
    return rows


async def _feed(client: httpx.AsyncClient, url: str, now: datetime) -> list[Source] | None:
    try:
        async with asyncio.timeout(FEED_TIMEOUT), client.stream("GET", url) as response:
            response.raise_for_status()
            data = bytearray()
            async for chunk in response.aiter_bytes():
                if len(data) + len(chunk) > MAX_BYTES:
                    return None
                data.extend(chunk)
            return _parse(bytes(data), now)
    except (httpx.HTTPError, TimeoutError, ValueError, ParseError, DefusedXmlException):
        return None


def _terms(text: str) -> set[str]:
    return set(re.findall(r"\b[a-z0-9]{2,}\b", text.lower())) - COMMON


async def latest(client: httpx.AsyncClient, query: str, now: datetime) -> list[Source]:
    """Bir nechta nashrdan mavzuga tegishli maqolalarni yangisidan boshlab oladi."""
    feeds = await asyncio.gather(*(_feed(client, url, now) for url in FEEDS))
    if all(feed is None for feed in feeds):
        raise UsageError("Yangiliklar manbalariga ulanib bo‘lmadi.")
    terms = _terms(query)
    matches = {}
    for feed in feeds:
        for item in feed or []:
            if terms & _terms(f"{item.title} {item.excerpt}"):
                matches[item.url] = item
    return sorted(matches.values(), key=lambda item: item.published, reverse=True)
