"""Debounce xizmati uchun testlar."""

from app.domain.messages import ChatMessage
from app.usecases.debounce import DebounceBuffer


def message(text: str, message_id: int, sender_id: int = 1) -> ChatMessage:
    return ChatMessage(chat_id=1, sender_id=sender_id, text=text, message_id=message_id)


def test_consecutive_messages_are_joined():
    buffer = DebounceBuffer()
    buffer.add(message("salom", 1))
    buffer.add(message("ishlaring qalay?", 2))

    assert buffer.pending_count(1) == 2
    assert buffer.is_latest(1, 2) is True
    assert buffer.pop(1) == "salom\nishlaring qalay?"


def test_old_message_is_not_latest_anymore():
    buffer = DebounceBuffer()
    buffer.add(message("birinchi", 1))
    buffer.add(message("ikkinchi", 2))

    assert buffer.is_latest(1, 1) is False
    assert buffer.is_latest(1, 2) is True


def test_pop_clears_the_queue():
    buffer = DebounceBuffer()
    buffer.add(message("salom", 1))

    assert buffer.pop(1) == "salom"
    assert buffer.pending_count(1) == 0
    assert buffer.pop(1) == ""


def test_clear_removes_user_state():
    buffer = DebounceBuffer()
    buffer.add(message("salom", 1))
    buffer.clear(1)

    assert buffer.pending_count(1) == 0
    assert buffer.is_latest(1, 1) is False


def test_users_are_kept_separately():
    buffer = DebounceBuffer()
    buffer.add(message("birinchi", 1, sender_id=10))
    buffer.add(message("ikkinchi", 2, sender_id=20))

    assert buffer.pop(10) == "birinchi"
    assert buffer.pop(20) == "ikkinchi"
