import pytest
from scraper.ops.robots import RobotsPolicy

ROBOTS = "User-agent: *\nDisallow: /private\n"


@pytest.mark.asyncio
async def test_allows_public_path():
    pol = RobotsPolicy(fetch_fn=lambda base: ROBOTS)
    assert await pol.allowed("https://x.com/public/page") is True


@pytest.mark.asyncio
async def test_blocks_disallowed_path():
    pol = RobotsPolicy(fetch_fn=lambda base: ROBOTS)
    assert await pol.allowed("https://x.com/private/secret") is False


@pytest.mark.asyncio
async def test_missing_robots_allows_all():
    pol = RobotsPolicy(fetch_fn=lambda base: None)
    assert await pol.allowed("https://x.com/anything") is True


@pytest.mark.asyncio
async def test_caches_per_domain():
    calls = []

    def fetch(base):
        calls.append(base)
        return ROBOTS

    pol = RobotsPolicy(fetch_fn=fetch)
    await pol.allowed("https://x.com/a")
    await pol.allowed("https://x.com/b")
    assert len(calls) == 1
