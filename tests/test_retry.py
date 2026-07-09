import pytest

from scraper.ops.retry import with_retry
from scraper.result import BlockedError


@pytest.mark.asyncio
async def test_retries_transient_then_succeeds():
    calls = {"n": 0}

    async def flaky():
        calls["n"] += 1
        if calls["n"] < 3:
            raise ConnectionError("dropped")
        return "ok"

    sleeps = []
    async def rec_sleep(s):
        sleeps.append(s)
    result = await with_retry(flaky, attempts=3, base_delay=1.0, sleep=rec_sleep)
    assert result == "ok"
    assert calls["n"] == 3
    assert sleeps == [1.0, 2.0]  # exponential backoff between the 3 attempts


@pytest.mark.asyncio
async def test_gives_up_after_attempts():
    async def always_fails():
        raise TimeoutError("nope")

    async def noop_sleep(s):
        pass

    with pytest.raises(TimeoutError):
        await with_retry(always_fails, attempts=2, sleep=noop_sleep)


@pytest.mark.asyncio
async def test_does_not_retry_blocked_error():
    calls = {"n": 0}

    async def blocked():
        calls["n"] += 1
        raise BlockedError("403", status=403)

    async def noop_sleep(s):
        pass

    with pytest.raises(BlockedError):
        await with_retry(blocked, attempts=5, sleep=noop_sleep)
    assert calls["n"] == 1  # a block escalates immediately, never retried
