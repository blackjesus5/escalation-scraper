import pytest
from scraper.ops.ratelimit import RateLimiter


@pytest.mark.asyncio
async def test_first_call_no_wait():
    waited = []
    rl = RateLimiter(min_interval_s=1.0, clock=lambda: 100.0, sleep=lambda s: waited.append(s))
    await rl.acquire("x.com")
    assert waited == []


@pytest.mark.asyncio
async def test_second_call_waits_remaining_interval():
    t = [100.0]
    waited = []

    async def fake_sleep(s):
        waited.append(s)

    rl = RateLimiter(min_interval_s=1.0, clock=lambda: t[0], sleep=fake_sleep)
    await rl.acquire("x.com")
    t[0] = 100.4
    await rl.acquire("x.com")
    assert waited == [pytest.approx(0.6)]


@pytest.mark.asyncio
async def test_per_domain_independent():
    waited = []

    async def fake_sleep(s):
        waited.append(s)

    rl = RateLimiter(min_interval_s=1.0, clock=lambda: 100.0, sleep=fake_sleep)
    await rl.acquire("a.com")
    await rl.acquire("b.com")
    assert waited == []


@pytest.mark.asyncio
async def test_interval_override_enforces_larger_gap():
    t = [100.0]
    waited = []
    async def fake_sleep(s):
        waited.append(s)
    rl = RateLimiter(min_interval_s=1.0, clock=lambda: t[0], sleep=fake_sleep)
    await rl.acquire("x.com")
    t[0] = 100.5
    # a robots Crawl-delay of 5s overrides the 1s default for this request
    await rl.acquire("x.com", interval=5.0)
    assert waited == [pytest.approx(4.5)]


@pytest.mark.asyncio
async def test_interval_override_ignored_when_smaller():
    t = [100.0]
    waited = []
    async def fake_sleep(s):
        waited.append(s)
    rl = RateLimiter(min_interval_s=2.0, clock=lambda: t[0], sleep=fake_sleep)
    await rl.acquire("x.com")
    t[0] = 100.5
    # override of 0.1s is smaller than the 2s floor -> floor wins
    await rl.acquire("x.com", interval=0.1)
    assert waited == [pytest.approx(1.5)]
