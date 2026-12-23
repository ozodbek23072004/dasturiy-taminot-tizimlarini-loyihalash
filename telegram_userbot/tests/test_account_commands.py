from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, Mock

import pytest
from telethon import functions, types

from app.account_commands import AccountCommands


@pytest.fixture
def commands():
    client = AsyncMock()
    client.add_event_handler = Mock()
    client.get_me.return_value = types.InputPeerUser(1, 2)
    client.get_entity.return_value = types.User(id=9, first_name="Ali", contact=True)
    return AccountCommands(client, lambda: True)


def event(text):
    return SimpleNamespace(raw_text=".tg " + text, out=True, fwd_from=None, via_bot_id=None,
                           chat_id=1, sender_id=1, is_private=True, reply=AsyncMock())


@pytest.mark.parametrize("change", [
    {"sender_id": 2}, {"chat_id": 2}, {"out": False}, {"is_private": False},
    {"fwd_from": object()}, {"via_bot_id": 9},
])
async def test_only_owner_in_saved_messages(commands, change):
    message = event("send @recipient Salom")
    vars(message).update(change)
    await commands.receive(message)
    commands.actions.client.send_message.assert_not_awaited()
    message.reply.assert_not_awaited()


@pytest.mark.parametrize("peer", [
    types.ChatEmpty(id=5), types.User(id=12, first_name="Ali"),
])
async def test_send_validation(commands, peer):
    client = commands.actions.client
    client.get_entity.return_value = peer
    client.send_message.return_value = SimpleNamespace(id=80)
    message = event("send @recipient Salom **Ali**")
    await commands.receive(message)
    if isinstance(peer, types.User):
        client.send_message.assert_awaited_once_with(peer, "Salom **Ali**", parse_mode=None, link_preview=False)
        assert "80" in message.reply.await_args.args[0]
    else:
        client.send_message.assert_not_awaited()


async def test_delete_requires_matching_chat_and_single_use_confirmation(commands):
    client = commands.actions.client
    message = SimpleNamespace(id=12, chat_id=8, raw_text="Salom")
    client.get_messages.return_value = message
    request = event("delete 9 12")
    assert "topilmadi" in await commands.run(request)
    assert commands.pending is None
    message.chat_id = 9
    prompt = await commands.run(request)
    client.delete_messages.assert_not_awaited()
    confirm = event("confirm " + prompt.split()[-1])
    await commands.run(confirm)
    await commands.run(confirm)
    client.delete_messages.assert_awaited_once_with(client.get_entity.return_value, [12], revoke=True)


@pytest.mark.parametrize("mode", ["expired", "wrong", "cancel", "valid"])
async def test_contact_confirmation(commands, mode):
    client = commands.actions.client
    await commands.run(event("add @ali Ali"))
    assert isinstance(client.await_args.args[0], functions.contacts.AddContactRequest)
    client.reset_mock()
    prompt = await commands.run(event("remove @ali"))
    token = prompt.split()[-1]
    if mode == "expired":
        commands.pending = (token, 0, commands.pending[2])
    elif mode == "cancel":
        await commands.run(event("cancel"))
    elif mode == "wrong":
        await commands.run(event("confirm wrong"))
    await commands.run(event("confirm " + token))
    if mode == "valid":
        assert isinstance(client.await_args.args[0], functions.contacts.DeleteContactsRequest)
    else:
        client.assert_not_awaited()


@pytest.mark.parametrize("kind", ["channel", "group"])
async def test_create_and_send(commands, kind):
    client = commands.actions.client
    peer = types.Channel(id=7, title="X", photo=types.ChatPhotoEmpty(), date=None,
                         broadcast=kind == "channel", megagroup=kind == "group")
    client.return_value = SimpleNamespace(chats=[peer])
    assert "Yaratildi" in await commands.run(event(kind + " X"))
    request = client.await_args.args[0]
    assert request.megagroup == (kind == "group")
    assert request.broadcast == (kind == "channel")
    client.get_entity.return_value = peer
    client.send_message.return_value = SimpleNamespace(id=10)
    assert "Yuborildi" in await commands.run(event("send -1000000000007 Salom"))


async def test_profile_changes(commands):
    client = commands.actions.client
    await commands.run(event("name Ali | Valiyev"))
    request = client.await_args.args[0]
    assert (request.first_name, request.last_name) == ("Ali", "Valiyev")
    photo = event("photo")
    photo.is_reply = True
    photo.get_reply_message = AsyncMock(return_value=SimpleNamespace(media=types.MessageMediaPhoto()))
    client.download_media.return_value = b"photo"
    await commands.run(photo)
    assert isinstance(client.await_args.args[0], functions.photos.UploadProfilePhotoRequest)


async def test_saved_outgoing_without_from_id(commands):
    message = event("help")
    message.sender_id = None
    await commands.receive(message)
    assert ".tg send" in message.reply.await_args.args[0]


async def test_mismatched_cached_peer(commands):
    result = await commands.run(event("send -9 Salom"))
    assert "ID mos kelmadi" in result
    commands.actions.client.send_message.assert_not_awaited()


async def test_lists(commands):
    client = commands.actions.client
    user = client.get_entity.return_value
    client.return_value = SimpleNamespace(users=[user])
    assert "9 · Ali" in await commands.run(event("contacts"))
    assert "yo‘q" in await commands.run(event("contacts 2"))
    client.iter_dialogs = MagicMock()
    client.iter_dialogs.return_value.__aiter__.return_value = [
        SimpleNamespace(is_group=False, is_channel=False, entity=user)
    ]
    assert "Chat · 9 · Ali" in await commands.run(event("chats"))
