"""Lidlarni aniqlash, xavfsiz Excel va vaqt chegaralarini tekshiradi."""

from contextlib import closing
from datetime import date, datetime, timedelta
from unittest.mock import AsyncMock, Mock
from zoneinfo import ZoneInfo

import pytest
from telethon import errors
from telethon.tl.types import User

from app.domain.messages import ChatMessage
from app.panel.leads import Status, classify
from app.panel.models import Project
from app.panel.reports import Reports, latest_periods, report_day
from app.panel.store import Store

ZONE = ZoneInfo("Asia/Tashkent")
CLOSE = datetime(2024, 3, 31, 20, tzinfo=ZONE)
PERSON = User(id=123, first_name="Admin", access_hash=4321)


@pytest.mark.parametrize("text", [
    "Salom", "Rahmat!", "Narxi kerak emas", "Meni qiziqtirmaydi", "Buyurtmani bekor qiling",
    "8600 1234 5678 9012", "123456", "не интересует", "Цена не нужна", "Not interested",
])
def test_negative(text):
    assert classify(text) is None


@pytest.mark.parametrize("text, hot", [
    ("Iphone narxi?", False), ("Қанча туради?", False), ("Сколько стоит доставка?", False),
    ("Qabulga yozilmoqchiman", True), ("Buyurtma bermoqchiman", True), ("Хочу купить", True),
    ("Qo‘ng‘iroq qiling", True), ("Do you offer delivery?", False), ("Kursga qiziqyapman", False),
])
def test_interest(text, hot):
    assert classify(text).hot == hot


@pytest.mark.parametrize("text", ["Telefonim 90 123-45-67", "+998 (90) 123 45 67", "901234567"])
def test_phone(text):
    assert classify(text).phone == "+998901234567"


def test_reporting_boundaries():
    assert report_day(CLOSE) == date(2024, 4, 1)
    assert report_day(CLOSE - timedelta(seconds=1)) == date(2024, 3, 31)
    day, week, month = latest_periods(CLOSE)
    assert month.start == date(2024, 2, 29)
    assert week.start == date(2024, 3, 24)
    assert day.start == date(2024, 3, 30)
    assert day.end == week.end == month.end == CLOSE.date()
    jan = datetime(2025, 1, 1, 1, tzinfo=ZONE)
    assert latest_periods(jan)[-1].start == date(2024, 11, 30)


@pytest.fixture
def sales(tmp_path):
    store = Store(tmp_path, "test")
    store.save(Project(id="a", name="Shop", role="Help", account=10, phone="+998900000001"),
               session="session")
    reports = Reports(store.db, store.cipher, ZONE)
    reports.configure("a", PERSON, CLOSE - timedelta(hours=2))
    with closing(store.db):
        yield store, reports


def record(store, when, uid, text):
    store.leads.record("a", ChatMessage(uid, uid, text), "Sensitive", "secret",
                       int(when.timestamp()), report_day(when).isoformat())


async def test_delivery_restart_and_cutoff(sales, tmp_path):
    store, reports = sales
    client = AsyncMock()
    before = CLOSE - timedelta(minutes=1)
    record(store, before, 1, "Narxi?")
    record(store, before, 1, "Buyurtma +998901234567")
    record(store, before, 2, "Salom")
    store.answered("a", report_day(before).isoformat())
    store.leads.change("a", 1, Status.WON)
    record(store, CLOSE, 3, "Narxi?")
    await reports.deliver("a", "Shop", client, before)
    client.send_message.assert_not_awaited()
    await reports.deliver("a", "Shop", client, CLOSE)
    peer, body = client.send_message.call_args.args
    assert peer.user_id == PERSON.id
    assert body.count("hisobot") == 3
    assert "Kiruvchi xabarlar — 3 · AI javoblari — 1" in body
    assert "Yangi lidlar — 1 · Kuchli qiziqish bildirganlar — 1" in body
    assert "Hozir bog‘lanish kerak — 1" in body
    assert not any(word in body for word in ("Sensitive", "secret", "998", "Buyurtma"))
    reopened = Store(tmp_path, "test")
    with closing(reopened.db):
        restarted = Reports(reopened.db, reopened.cipher, ZONE)
        await restarted.deliver("a", "Shop", client, CLOSE + timedelta(hours=6))
        client.send_message.assert_awaited_once()
        await restarted.deliver("a", "Shop", client, CLOSE + timedelta(days=1))
        body = client.send_message.call_args.args[1]
        assert "Kiruvchi xabarlar — 1" in body and body.count("hisobot") == 1


async def test_retry_flood_and_disable(sales):
    _, reports = sales
    client = AsyncMock()
    client.send_message.side_effect = [errors.FloodWaitError(request=None, capture=180), None]
    await reports.deliver("a", "Shop", client, CLOSE)
    assert "a" in reports.failed
    await reports.deliver("a", "Shop", client, CLOSE + timedelta(minutes=1))
    client.send_message.assert_awaited_once()
    await reports.deliver("a", "Shop", client, CLOSE + timedelta(minutes=4))
    assert "a" not in reports.failed and client.send_message.await_count == 2
    reports.configure("a", None, CLOSE)
    await reports.deliver("a", "Shop", client, CLOSE + timedelta(days=1))
    assert client.send_message.await_count == 2


async def test_export_failure_keeps_previous_file_and_retries(sales, tmp_path, monkeypatch):
    from app.panel.excel import Exports

    store, _ = sales
    exports = Exports(tmp_path, store.leads, ZONE)
    record(store, CLOSE, 7, "Buyurtma beraman")
    await exports.flush()
    original = exports.path("a").read_bytes()
    record(store, CLOSE, 7, "+998 90 123 45 67")
    assert store.leads.page("a", None, 0)["items"][0]["reason"] == "Buyurtma"
    with monkeypatch.context() as patch:
        patch.setattr("app.panel.excel.os.replace", Mock(side_effect=OSError("Disk full")))
        await exports.flush()
    assert "a" in exports.failed and exports.path("a").read_bytes() == original
    await exports.flush()
    assert "a" not in exports.failed and exports.path("a").read_bytes() != original
