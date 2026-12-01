"""Predmet sohasi obyektlarining validatsiyasi uchun testlar."""

import pytest

from app.domain.errors import (
    DomainError,
    EmptyMessageError,
    InvalidChatError,
    InvalidUserError,
    MessageTooLongError,
)
from app.domain.messages import MAX_TEXT_LENGTH, ChatMessage
from app.domain.rate_limit import RateLimiter
from app.domain.users import MAX_NAME_LENGTH, UserProfile


def make_message(**overrides) -> ChatMessage:
    base = dict(chat_id=1, sender_id=2, text="Salom")
    base.update(overrides)
    return ChatMessage(**base)


def test_normal_message_is_valid():
    message = make_message()
    assert message.text == "Salom"
    assert message.age_seconds == 0.0


def test_empty_text_is_rejected():
    with pytest.raises(EmptyMessageError):
        make_message(text="   \n  ")


def test_chat_id_must_be_positive():
    with pytest.raises(InvalidChatError):
        make_message(chat_id=0)


def test_sender_id_must_be_positive():
    with pytest.raises(InvalidUserError):
        make_message(sender_id=-5)


def test_too_long_text_is_rejected():
    with pytest.raises(MessageTooLongError):
        make_message(text="x" * (MAX_TEXT_LENGTH + 1))


def test_text_at_the_limit_is_allowed():
    message = make_message(text="x" * MAX_TEXT_LENGTH)
    assert len(message.text) == MAX_TEXT_LENGTH


def test_truncated_returns_valid_copy():
    long_text = "a" * 1500
    short = make_message(text=long_text).truncated(1200)
    assert len(short.text) == 1200
    assert short.chat_id == 1


def test_profile_accepts_known_language():
    profile = UserProfile(user_id=2, name="Dilnoza", language="uz")
    assert profile.display_name == "Dilnoza"


def test_profile_rejects_unknown_language():
    with pytest.raises(InvalidUserError):
        UserProfile(user_id=2, name="Ali", language="de")


def test_profile_name_length_is_checked():
    with pytest.raises(InvalidUserError):
        UserProfile(user_id=2, name="n" * (MAX_NAME_LENGTH + 1))


def test_profile_without_name_gets_neutral_title():
    profile = UserProfile(user_id=7, name="  ")
    assert profile.display_name == "foydalanuvchi #7"


def test_rate_limiter_rejects_zero_limit():
    with pytest.raises(DomainError):
        RateLimiter(per_minute=0, per_hour=10)


def test_rate_state_shows_remaining_slots():
    limiter = RateLimiter(per_minute=3, per_hour=10)
    limiter.record()
    limiter.record()

    state = limiter.state()
    assert state.minute_count == 2
    assert state.hour_count == 2
    assert state.remaining(3, 10) == (1, 8)


def test_domain_errors_are_value_errors():
    # interfeys `except ValueError` bilan ham ushlab olishi mumkin
    assert issubclass(DomainError, ValueError)
