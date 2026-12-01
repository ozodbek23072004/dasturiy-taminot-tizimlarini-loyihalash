"""Anti-ban limiti (RateLimiter) uchun testlar."""

from app.domain.rate_limit import RateLimiter


def test_limit_not_reached_at_start():
    limiter = RateLimiter(per_minute=3, per_hour=10)
    assert limiter.allow() is True
    assert limiter.counts() == (0, 0)


def test_limit_reached_after_enough_replies():
    limiter = RateLimiter(per_minute=3, per_hour=10)
    for _ in range(3):
        limiter.record()
    assert limiter.allow() is False
    assert limiter.counts() == (3, 3)


def test_reset_clears_counters():
    limiter = RateLimiter(per_minute=2, per_hour=5)
    limiter.record()
    limiter.record()
    assert limiter.allow() is False

    limiter.reset()
    assert limiter.allow() is True
