"""Anti-ban limitlari uchun testlar."""

from app.core import limits


def setup_function():
    limits.reset()


def test_limit_not_reached_at_start():
    assert limits.rate_limited(per_minute=3, per_hour=10) is False


def test_limit_reached_after_enough_replies():
    for _ in range(3):
        limits.record_reply()
    assert limits.rate_limited(per_minute=3, per_hour=10) is True


def test_counters_return_ints():
    limits.record_reply()
    per_minute, per_hour = limits.counters()
    assert per_minute == 1
    assert per_hour == 1
