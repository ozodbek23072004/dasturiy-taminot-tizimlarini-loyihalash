"""Internet qidiruvida kalitsiz ishlash va eskirgan natijalarni cheklash."""

from datetime import datetime, timedelta, timezone
from email.utils import format_datetime

import httpx
import pytest

from app.panel import news, research


@pytest.mark.parametrize("status", [None, 401, 429, 432, 433, 434, 503, 200])
async def test_keyless_and_quota_fallback(monkeypatch, status):
    calls = []
    now = datetime.now(timezone.utc)

    def item(title, days):
        date = format_datetime(now - timedelta(days=days))
        return f"""<item><title>{title}</title><link>https://example.org/{title}</link>
            <description>Detailed information about this particular article.</description>
            <pubDate>{date}</pubDate></item>"""

    def respond(request):
        calls.append(request.method)
        if request.method == "POST":
            return httpx.Response(status, json={"results": []})
        assert "Authorization" not in request.headers
        if request.url.host == "broken.example":
            return httpx.Response(200, text="invalid XML")
        rows = [item("robots-old", 8), item("robots-yesterday", 1), item("robots-future", -1),
                item("sports", 0), item("robots-today", 0)]
        return httpx.Response(200, text="<rss><channel>" + "".join(rows) + "</channel></rss>")

    client = httpx.AsyncClient(transport=httpx.MockTransport(respond))
    monkeypatch.setattr(httpx, "AsyncClient", lambda **kwargs: client)
    monkeypatch.setattr(news, "FEEDS", ("https://broken.example", "https://example.org/feed"))
    items = await research.search("robots", "news", "test-key" if status else "")
    assert [row.title for row in items] == ["robots-today", "robots-yesterday"]
    assert calls.count("POST") == int(status is not None)


@pytest.mark.parametrize("value", ["", "not a date", "2020-01-01", "2020-01-01T10:00:00Z"])
def test_missing_or_stale_date(value):
    assert news.published(value, datetime.now(timezone.utc)) is None
