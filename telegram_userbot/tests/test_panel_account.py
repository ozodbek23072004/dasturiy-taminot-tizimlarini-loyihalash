"""Paneldagi Telegram amallarini ikki mustaqil sinov sessiyasida tekshiradi."""

from datetime import datetime, timezone
from io import BytesIO
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from fastapi.testclient import TestClient
from PIL import Image
from telethon import errors, functions, types, utils

from app.panel.server import create_panel
from app.panel.telegram import Manager
from test_panel import PASSWORD, SETTINGS, Telegram, create, login, upload


class AccountClient(Telegram):
    def __init__(self, session=""):
        super().__init__(session)
        self.user = types.User(id=42, first_name="Ali", username="ali", contact=True)
        self.peers = [self.user, self.channel(10, "Yangiliklar"), self.channel(11, "Jamoa", False)]
        self.requests = []
        self.history = {}
        self.upload_file = AsyncMock(return_value="file")
        self.delete_messages = AsyncMock(side_effect=self._delete)

    @staticmethod
    def channel(number, title, broadcast=True):
        return types.Channel(id=number, title=title, photo=types.ChatPhotoEmpty(), date=None,
                             broadcast=broadcast, megagroup=not broadcast)

    async def get_me(self):
        return types.User(id=int(self.phone), first_name="Nodira", last_name="Aliyeva", is_self=True)

    async def __call__(self, request):
        self.requests.append(request)
        if isinstance(request, functions.contacts.GetContactsRequest):
            return SimpleNamespace(users=[self.user] if self.user.contact else [])
        if isinstance(request, functions.channels.CreateChannelRequest):
            peer = self.channel(len(self.peers) + 12, request.title, request.broadcast)
            self.peers.append(peer)
            return SimpleNamespace(chats=[peer])
        if isinstance(request, functions.contacts.DeleteContactsRequest):
            self.user.contact = False
        if isinstance(request, functions.contacts.AddContactRequest):
            self.user.contact = True

    async def iter_dialogs(self):
        for obj in self.peers:
            yield SimpleNamespace(entity=obj, is_group=getattr(obj, "megagroup", False),
                                  is_channel=isinstance(obj, types.Channel))

    async def get_entity(self, address):
        for obj in self.peers:
            if address in (utils.get_peer_id(obj), '@' + (obj.username or '')):
                return obj
        raise ValueError

    def _rows(self, peer):
        key = utils.get_peer_id(peer)
        return self.history.setdefault(key, [self._message(key, 1, "Assalomu alaykum!", False)])

    def _message(self, key, number, text, out):
        return SimpleNamespace(chat_id=key, id=number, raw_text=text, out=out, sender=None,
                               date=datetime.now(timezone.utc))

    async def get_messages(self, peer, ids=None, limit=None, offset_id=0):
        rows = self._rows(peer)
        if ids:
            return next((row for row in rows if row.id == ids), None)
        return [row for row in rows if not offset_id or row.id < offset_id][:limit]

    async def send_message(self, peer, text, **kwargs):
        self.sent.append((utils.get_peer_id(peer), text))
        rows = self._rows(peer)
        message = self._message(utils.get_peer_id(peer), len(rows) + 1, text, True)
        rows.insert(0, message)
        return message

    async def _delete(self, peer, ids, revoke):
        rows = self._rows(peer)
        rows[:] = [row for row in rows if row.id not in ids]


@pytest.fixture
def browser(tmp_path, monkeypatch):
    monkeypatch.setenv("PANEL_PASSWORD", PASSWORD)
    monkeypatch.setattr(Manager, "_client", lambda self, session="": AccountClient(session))
    with TestClient(create_panel(SETTINGS, tmp_path)) as client:
        login(client)
        yield client


def call(browser, key, action, **data):
    return browser.post(f"/panel/projects/{key}/telegram", json={"action": action, **data})


def test_separate_accounts_and_admin(browser):
    key = create(browser)
    other = create(browser, "+998900000002", name="Klinika")
    workers = browser.app.state.manager.workers
    items = call(browser, key, "chats").json()["items"]
    assert [item["kind"] for item in items] == ["Chat", "Kanal", "Guruh"]
    for item in items:
        peer = item["id"]
        assert call(browser, key, "send", peer=peer, text="Salom").is_success
        assert call(browser, key, "messages", address=peer).json()["items"][0]["text"] == "Salom"
    assert not workers[other].client.sent
    assert call(browser, key, "messages", address="@ali").json()["peer"]["id"] == "42"
    assert call(browser, key, "send", peer="42 123", text="Salom").status_code == 422
    assert call(browser, key, "send", peer="42", text="  ").status_code == 422
    assert call(browser, key, "messages", address="777000").status_code == 422
    assert call(browser, "bad", "chats").status_code == 404
    browser.post(f"/panel/projects/{key}/power?enabled=false")
    assert call(browser, key, "chats").status_code == 409
    browser.post("/logout")
    assert call(browser, other, "chats").status_code == 401


def test_delete_is_scoped_and_single_use(browser):
    key = create(browser)
    other = create(browser, "+998900000002")
    client = browser.app.state.manager.workers[key].client
    token = call(browser, key, "delete", peer="42", message=1).json()["token"]
    assert call(browser, other, "confirm", token=token).status_code == 422
    client.delete_messages.assert_not_awaited()
    assert call(browser, key, "confirm", token=token).is_success
    assert call(browser, key, "confirm", token=token).status_code == 422
    client.delete_messages.assert_awaited_once_with(client.user, [1], revoke=True)
    assert call(browser, key, "delete", peer="42", message=1).status_code == 422


def test_contacts_cancel_and_new_session(browser):
    key = create(browser)
    assert call(browser, key, "contacts").json()["items"][0]["name"] == "Ali"
    token = call(browser, key, "remove", peer="42").json()["token"]
    assert call(browser, key, "cancel", token=token).is_success
    assert call(browser, key, "confirm", token=token).status_code == 422
    token = call(browser, key, "remove", peer="42").json()["token"]
    login(browser)
    assert call(browser, key, "confirm", token=token).status_code == 422
    token = call(browser, key, "remove", peer="42").json()["token"]
    assert call(browser, key, "confirm", token=token).is_success
    assert not call(browser, key, "contacts").json()["items"]
    assert call(browser, key, "add", address="@ali", name="Ali Valiyev").is_success
    assert call(browser, key, "contacts").json()["items"]


def test_profile_photo_and_creation(browser):
    key = create(browser)
    client = browser.app.state.manager.workers[key].client
    assert call(browser, key, "profile").json()["first"] == "Nodira"
    assert call(browser, key, "name", first="Aziza", last="").is_success
    assert client.requests[-1].first_name == "Aziza"
    for action in ("group", "channel"):
        assert call(browser, key, action, title="Sinov").is_success
        assert client.requests[-1].broadcast == (action == "channel")
    assert call(browser, key, "photo", data="ZXhhbXBsZQ==").status_code == 422
    client.upload_file.assert_not_awaited()
    raw = BytesIO()
    Image.new("RGBA", (130, 100)).save(raw, "PNG")
    assert call(browser, key, "photo", data=upload("a.png", raw.getvalue())["data"]).is_success
    with Image.open(BytesIO(client.upload_file.await_args.args[0])) as image:
        assert image.format == "JPEG" and image.size == (100, 100)
    assert isinstance(client.requests[-1], functions.photos.UploadProfilePhotoRequest)


def test_permission_and_timeout(browser):
    key = create(browser)
    client = browser.app.state.manager.workers[key].client
    client.send_message = AsyncMock(side_effect=errors.ChatWriteForbiddenError(request=None))
    assert call(browser, key, "send", peer="42", text="Salom").status_code == 400
    client.send_message.side_effect = errors.FloodWaitError(request=None, capture=25)
    assert call(browser, key, "send", peer="42", text="Salom").status_code == 429
    client.send_message.side_effect = TimeoutError
    assert call(browser, key, "send", peer="42", text="Salom").status_code == 502


def test_older_messages_and_expired_confirmation(browser):
    from dataclasses import replace

    key = create(browser)
    worker = browser.app.state.manager.workers[key]
    tg = worker.client
    tg.history[42] = [tg._message(42, number, "Sinov", True) for number in range(25, 0, -1)]
    page = call(browser, key, "messages", address="42").json()
    assert page["more"] and len(page["items"]) == 20
    older = call(browser, key, "messages", address="42", before=page["items"][-1]["id"]).json()
    assert not older["more"] and [row["id"] for row in older["items"]] == [5, 4, 3, 2, 1]
    token = call(browser, key, "delete", peer="42", message=1).json()["token"]
    worker.account.pending = replace(worker.account.pending, expires=0)
    assert call(browser, key, "confirm", token=token).status_code == 422
    tg.delete_messages.assert_not_awaited()


def test_per_peer_ai_and_publication(browser):
    key = create(browser)
    worker = browser.app.state.manager.workers[key]
    channel = worker.client.peers[1]
    peer = str(utils.get_peer_id(channel))
    complete = AsyncMock(return_value="Bugun ochiq eshiklar kuni!")
    worker.engine.provider.complete = complete

    def request(action, **fields):
        return call(browser, key, action, peer=peer, **fields)

    assert request("permission", enabled=True).status_code == 422
    channel.admin_rights = types.ChatAdminRights(post_messages=True)
    assert request("draft", text="Tadbir").status_code == 422
    assert request("permission", enabled=True).is_success
    draft = request("draft", text="Tadbir").json()["text"]
    assert not worker.client.sent
    assert request("publish", text=draft).is_success
    assert worker.client.sent == [(int(peer), draft)]
    assert request("permission", enabled=False).is_success
    assert request("publish", text=draft).status_code == 422
    assert call(browser, key, "publish", peer="42", text=draft).status_code == 422
    assert len(worker.client.sent) == 1


def test_private_and_group_permissions(browser):
    from test_panel import incoming

    key = create(browser)
    worker = browser.app.state.manager.workers[key]
    complete = AsyncMock(return_value="Javob")
    worker.engine.provider.complete = complete
    assert call(browser, key, "messages", address="@ali").json()["peer"]["ai"]
    assert call(browser, key, "permission", peer="42", enabled=False).is_success
    event = incoming("Salom", uid=42)
    browser.portal.call(worker.receive, event)
    event.is_private = False
    event.is_group = True
    event.chat_id = utils.get_peer_id(worker.client.peers[2])
    event.reply = AsyncMock()
    browser.portal.call(worker.receive, event)
    complete.assert_not_called()
    peer = str(event.chat_id)
    assert call(browser, key, "permission", peer=peer, enabled=True).is_success
    browser.portal.call(worker.receive, event)
    event.reply.assert_awaited_once_with("Javob", parse_mode=None, link_preview=False)
    assert not worker.client.sent
    assert not call(browser, key, "messages", address="@ali").json()["peer"]["ai"]


@pytest.mark.parametrize("with_photo", [False, True])
def test_channel_research_and_daily_schedule(browser, monkeypatch, with_photo):
    from datetime import timedelta
    from app.panel import research

    key = create(browser)
    worker = browser.app.state.manager.workers[key]
    channel = worker.client.peers[1]
    channel.creator = True
    peer = str(utils.get_peer_id(channel))
    plans = worker.engine.store.plans
    now = datetime.now(worker.engine.zone)
    fields = dict(peer=peer, topic="Robotlar", active=True, clock="00:00", mode="wiki")
    assert call(browser, key, "schedule", **fields).status_code == 422
    assert call(browser, key, "permission", peer=peer, enabled=True).is_success
    assert call(browser, key, "schedule", **dict(fields, clock="24:00")).status_code == 422
    assert call(browser, key, "schedule", **dict(fields, mode="news")).is_success
    assert call(browser, key, "schedule", **fields).json()["active"]
    source = research.Source("Robotics", "https://en.wikipedia.org/wiki/Robotics",
                             "Robotics involves building robots that perform tasks automatically.")
    photo = BytesIO() if with_photo else None
    find = AsyncMock(return_value=photo)
    monkeypatch.setattr("app.panel.post_photo.find", find)
    worker.client.send_file = AsyncMock()
    lookup = AsyncMock(return_value=[source])
    monkeypatch.setattr(research, "search", lookup)
    body = "Robototexnika avtomatik vazifa bajaradigan robotlar yaratishni o‘rganadi."
    worker.engine.provider.complete = AsyncMock(side_effect=["robotics", "1\n" + body] * 3)
    draft = call(browser, key, "research", **fields).json()["text"]
    assert draft.endswith(source.url) and not worker.client.sent
    tomorrow = now + timedelta(days=1)
    browser.portal.call(plans.run, worker, tomorrow)
    browser.portal.call(plans.run, worker, tomorrow)
    find.assert_awaited_once_with(source, draft)
    if with_photo:
        worker.client.send_file.assert_awaited_once_with(channel, photo, caption=draft, parse_mode=None)
        assert not worker.client.sent
    else:
        assert worker.client.sent == [(int(peer), draft)]
    assert lookup.await_count == 2
    browser.portal.call(plans.run, worker, now + timedelta(days=2))
    assert len(worker.client.sent) + worker.client.send_file.await_count == 1
    assert "Yangi manba" in call(browser, key, "messages", address=peer).json()["peer"]["plan"]["status"]
    assert call(browser, key, "permission", peer=peer, enabled=False).is_success
    assert not call(browser, key, "messages", address=peer).json()["peer"]["plan"]["active"]


def test_disable_during_auto_research(browser, monkeypatch):
    from datetime import timedelta
    from app.panel import research

    key = create(browser)
    worker = browser.app.state.manager.workers[key]
    channel = worker.client.peers[1]
    channel.creator = True
    peer = str(utils.get_peer_id(channel))
    store = worker.engine.store
    assert call(browser, key, "permission", peer=peer, enabled=True).is_success
    fields = dict(peer=peer, topic="Fizika", active=True, clock="00:00", mode="wiki")
    assert call(browser, key, "schedule", **fields).is_success

    async def disable(*args):
        store.set_ai(key, int(peer), False)
        return "Fizika", research.Source("Physics", "https://en.wikipedia.org/wiki/Physics", "")

    monkeypatch.setattr(research, "prepare", disable)
    browser.portal.call(store.plans.run, worker, datetime.now(worker.engine.zone) + timedelta(days=1))
    assert not worker.client.sent


@pytest.mark.parametrize("mode", ["general", "news"])
async def test_web_search_request(mode, monkeypatch):
    from app.panel import research

    response = SimpleNamespace(raise_for_status=lambda: None, json=lambda: {
        "results": [{"title": "Science", "url": "https://example.org/article", "content": "Facts from a sufficiently detailed news article.",
                     "images": ["https://example.org/logo.jpg", "https://example.org/news.jpg"],
                     "published_date": datetime.now(timezone.utc).isoformat()}]
    })
    request = AsyncMock(return_value=response)
    monkeypatch.setattr(research.httpx.AsyncClient, "post", request)
    result = await research.search("science", mode, "test-key")
    assert result[0].url == "https://example.org/article"
    fields = request.await_args.kwargs
    assert fields["headers"]["Authorization"] == "Bearer test-key"
    assert fields["json"]["include_images"]
    assert result[0].image == "https://example.org/news.jpg"
    assert fields["json"]["topic"] == mode
    assert fields["json"].get("time_range") == ("week" if mode == "news" else None)


@pytest.mark.parametrize("with_photo", [False, True])
def test_auto_post_unknown_delivery_is_not_replayed(browser, monkeypatch, with_photo):
    from datetime import timedelta
    from app.panel import research

    key = create(browser)
    worker = browser.app.state.manager.workers[key]
    channel = worker.client.peers[1]
    channel.creator = True
    peer = str(utils.get_peer_id(channel))
    plans = worker.engine.store.plans
    assert call(browser, key, "permission", peer=peer, enabled=True).is_success
    assert call(browser, key, "schedule", peer=peer, topic="Fan", active=True,
                clock="00:00", mode="wiki").is_success
    url = "https://en.wikipedia.org/wiki/Science"
    prepare = AsyncMock(return_value=("Fan", research.Source("Science", url, "")))
    photo = BytesIO() if with_photo else None
    monkeypatch.setattr("app.panel.post_photo.find", AsyncMock(return_value=photo))
    worker.client.send_file = AsyncMock(side_effect=TimeoutError)
    monkeypatch.setattr(research, "prepare", prepare)
    worker.client.send_message = AsyncMock(side_effect=TimeoutError)
    tomorrow = datetime.now(worker.engine.zone) + timedelta(days=1)
    browser.portal.call(plans.run, worker, tomorrow)
    browser.portal.call(plans.run, worker, tomorrow)
    if with_photo:
        worker.client.send_file.assert_awaited_once_with(channel, photo, caption="Fan", parse_mode=None)
        worker.client.send_message.assert_not_called()
    else:
        worker.client.send_message.assert_awaited_once()
    assert "noma’lum" in call(browser, key, "messages", address=peer).json()["peer"]["plan"]["status"]
    assert browser.portal.call(plans.used, key, int(peer)) == {url}


def test_multiple_channel_times(browser, monkeypatch):
    from datetime import timedelta
    from app.panel import research
    from app.account_actions import UsageError

    key = create(browser)
    worker = browser.app.state.manager.workers[key]
    channel = worker.client.peers[1]
    channel.creator = True
    peer = str(utils.get_peer_id(channel))
    assert call(browser, key, "permission", peer=peer, enabled=True).is_success
    fields = dict(peer=peer, topic="Fan", mode="news", active=True)
    for times in ([], ["08:00", "08:00"], ["25:10"], ["09:61"]):
        assert call(browser, key, "schedule", times=times, **fields).status_code == 422
    times = ["19:00", "08:00", "12:30"]
    plan = call(browser, key, "schedule", times=times, **fields).json()
    assert plan["times"] == sorted(times)
    plans = worker.engine.store.plans
    today = datetime.now(worker.engine.zone) + timedelta(days=1)
    source = research.Source("Science", "https://example.org/science", "")
    prepare = AsyncMock(side_effect=[UsageError("Manba yo‘q"), ("Fan", source)])
    monkeypatch.setattr(research, "prepare", prepare)
    monkeypatch.setattr("app.panel.post_photo.find", AsyncMock(return_value=None))
    for hour, minute in [(7, 59), (8, 0), (8, 0), (12, 29), (12, 30), (12, 30)]:
        browser.portal.call(plans.run, worker, today.replace(hour=hour, minute=minute))
    assert prepare.await_count == 2
    assert worker.client.sent == [(int(peer), "Fan")]
    saved = call(browser, key, "messages", address=peer).json()["peer"]["plan"]
    assert [row["attempted"] for row in saved["slots"]] == [today.date().isoformat()] * 2 + [""]
    assert saved["slots"][0]["status"] == "Manba yo‘q"


def test_slot_migration_and_schedule_edits(tmp_path):
    from app.panel.store import Store
    from app.panel.autopost import Plans

    store = Store(tmp_path, "model")
    db = store.db
    with db:
        db.execute("INSERT INTO projects VALUES('p','phone',1,'name','role',NULL,1,'',0,'session')")
        db.execute("""INSERT INTO channel_plans VALUES
            ('p',-1,'Old','wiki','08:00',1,'old','2026-01-01','2026-01-02','Sent')""")
    plans = Plans(db)
    assert plans.get('p', -1)['slots'] == [dict(clock='08:00', attempted='2026-01-02', status='Sent')]
    now = datetime(2026, 1, 2, 8, 0)
    plans.save("p", -1, "News", "news", ["09:00"], True, now)
    plans.save("p", -1, "News", "news", ["07:00", "08:00", "09:00"], True, now)
    plans.save("p", -2, "Other", "wiki", ["13:00"], True, now)
    plans = Plans(db)
    assert plans.get("p", -1)["slots"][1]["attempted"] == "2026-01-02"
    assert plans.get("p", -2)["times"] == ["13:00"]
    assert db.execute("SELECT starts FROM channel_slots WHERE clock='07:00'").fetchone()[0] == '2026-01-03'
    db.close()
