from app.services.rate_limit import SlidingWindowLimiter, comment_limiter
from conftest import ALICE, BOB, post


def test_limiter_allows_five_then_blocks_then_recovers():
    now = [1000.0]
    lim = SlidingWindowLimiter(limit=5, window=60, clock=lambda: now[0])
    for _ in range(5):
        assert lim.try_acquire("u") == 0
        now[0] += 1                      # quick replies, 1s apart: all fine
    assert lim.try_acquire("u") == 55    # 6th: wait until the 1st ages out
    now[0] += 55
    assert lim.try_acquire("u") == 0     # window slid forward


def test_limit_is_per_user():
    lim = SlidingWindowLimiter(limit=1, window=60)
    assert lim.try_acquire("a") == 0
    assert lim.try_acquire("a") > 0
    assert lim.try_acquire("b") == 0


def test_api_returns_429_with_retry_after(client, checker):
    comment_limiter.limit = 2
    assert post(client, "one").status_code == 201
    assert post(client, "two").status_code == 201
    r = post(client, "three")
    assert r.status_code == 429
    assert int(r.headers["Retry-After"]) >= 1
    assert "too fast" in r.json()["detail"]
    assert post(client, "other user", headers=BOB).status_code == 201
