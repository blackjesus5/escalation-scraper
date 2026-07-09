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


@pytest.mark.asyncio
async def test_crawl_delay_read_from_robots():
    robots = "User-agent: *\nCrawl-delay: 7\n"
    p = RobotsPolicy(fetch_fn=lambda u: robots)
    await p.allowed("https://x.com/a")   # populates cache
    assert p.crawl_delay("https://x.com/a") == 7.0


@pytest.mark.asyncio
async def test_crawl_delay_none_when_unset():
    p = RobotsPolicy(fetch_fn=lambda u: "User-agent: *\nDisallow:\n")
    await p.allowed("https://x.com/a")
    assert p.crawl_delay("https://x.com/a") is None
