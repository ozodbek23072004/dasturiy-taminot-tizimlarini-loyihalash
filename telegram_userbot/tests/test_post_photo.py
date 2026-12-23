"""Maqola muqovasini tanlash va xavfsiz yuklash sinovlari."""

from io import BytesIO
from unittest.mock import AsyncMock

import httpx
import pytest
from PIL import Image

from app.panel import post_photo
from app.panel.news import Source

ARTICLE = Source("News", "https://example.org/story", "", image="https://example.org/rss.jpg")


def _png():
    stream = BytesIO()
    Image.new("RGB", (640, 360)).save(stream, "PNG")
    return stream.getvalue()


@pytest.mark.parametrize("broken", [False, True])
async def test_cover_then_feed(monkeypatch, broken):
    html = b'<meta content="/main.png" property="og:image">'
    png = _png()
    fetch = AsyncMock(side_effect=[(ARTICLE.url, html), ("", b"invalid" if broken else png), ("", png)])
    monkeypatch.setattr(post_photo, "_fetch", fetch)
    photo = await post_photo.find(ARTICLE, "Yangilik")
    assert photo.name == "news.jpg" and photo.tell() == 0
    assert Image.open(photo).format == "JPEG"
    assert fetch.await_args_list[1].args[1] == "https://example.org/main.png"
    assert fetch.await_count == (3 if broken else 2)
    if broken:
        assert fetch.await_args.args[1] == ARTICLE.image


async def test_long_caption_preserves_text(monkeypatch):
    fetch = AsyncMock()
    monkeypatch.setattr(post_photo, "_fetch", fetch)
    assert await post_photo.find(ARTICLE, "🌐" * 513) is None
    fetch.assert_not_called()


@pytest.mark.parametrize("url", ["https://127.0.0.1", "https://169.254.169.254",
                                 "http://example.org", "https://example.org:8000"])
async def test_unsafe_image_url(url):
    with pytest.raises(ValueError):
        await post_photo._public_url(httpx.URL(url))


async def test_redirect_rechecks_destination():
    def respond(request):
        assert request.url.host == "8.8.8.8"
        return httpx.Response(302, headers={"Location": "https://127.0.0.1/secret"})

    async with httpx.AsyncClient(transport=httpx.MockTransport(respond)) as client:
        with pytest.raises(ValueError):
            await post_photo._fetch(client, "https://8.8.8.8/", page=False)
