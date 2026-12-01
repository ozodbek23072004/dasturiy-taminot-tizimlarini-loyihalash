"""«Javob berish kerakmi?» qoidasi uchun testlar.

Bu testlarda Telegram ham, internet ham kerak emas — ChatMessage oddiy
obyekt bo'lgani uchun uni qo'lda yasash kifoya.
"""

from app.domain.messages import BotState, ChatMessage
from app.usecases.should_reply import ReplyPolicy, ShouldReply


def make_message(**overrides) -> ChatMessage:
    base = dict(
        chat_id=1,
        sender_id=2,
        text="Salom, ishlaring qalay?",
        message_id=10,
        is_private=True,
        is_incoming=True,
    )
    base.update(overrides)
    return ChatMessage(**base)


def policy(**overrides) -> ReplyPolicy:
    base = dict(
        only_contacts=False,
        max_age_seconds=300,
        reply_chance=1.0,
        ignored_ids=frozenset({777000}),
    )
    base.update(overrides)
    return ReplyPolicy(**base)


def test_normal_private_message_is_answered():
    assert ShouldReply(policy())(make_message(), BotState()) is True


def test_group_message_is_ignored():
    assert ShouldReply(policy())(make_message(is_private=False), BotState()) is False


def test_bot_message_is_ignored():
    assert ShouldReply(policy())(make_message(is_bot=True), BotState()) is False


def test_empty_message_is_ignored():
    assert ShouldReply(policy())(make_message(text="   "), BotState()) is False


def test_old_message_is_ignored():
    assert ShouldReply(policy())(make_message(age_seconds=999), BotState()) is False


def test_global_off_blocks_everything():
    state = BotState(ai_enabled=False)
    assert ShouldReply(policy())(make_message(), state) is False


def test_chat_off_blocks_only_that_chat():
    state = BotState(chat_off={1})
    assert ShouldReply(policy())(make_message(), state) is False
    assert ShouldReply(policy())(make_message(chat_id=5), state) is True


def test_only_contacts_filters_strangers():
    strict = policy(only_contacts=True)
    assert ShouldReply(strict)(make_message(is_contact=False), BotState()) is False
    assert ShouldReply(strict)(make_message(is_contact=True), BotState()) is True


def test_zero_reply_chance_never_answers():
    assert ShouldReply(policy(reply_chance=0.0))(make_message(), BotState()) is False
