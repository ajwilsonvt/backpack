from backpack.ratelimit import MemoryRateLimiter


def test_window_slides_and_reset_forgets():
    now = [0.0]
    limiter = MemoryRateLimiter(limit=2, window_seconds=60, clock=lambda: now[0])
    assert limiter.attempt('a') == 0
    assert limiter.attempt('a') == 0
    assert limiter.attempt('a') == 61
    assert limiter.attempt('b') == 0
    now[0] = 60.0
    assert limiter.attempt('a') == 0
    limiter.attempt('a')
    limiter.reset('a')
    assert limiter.attempt('a') == 0
