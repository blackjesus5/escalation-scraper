import pytest
from scraper.crawl import Crawler
from scraper.result import ScrapeResult, BlockedError


class FakeOrch:
    def __init__(self):
        self.seen = []

    async def scrape(self, url):
        self.seen.append(url)
        return ScrapeResult(url=url, markdown=f"# {url}", tier=1, status=200)


@pytest.mark.asyncio
async def test_crawls_all_urls():
    orch = FakeOrch()
    c = Crawler(orch, respect_robots=False)
    results = [r async for r in c.crawl(["https://x.com/a", "https://x.com/b"])]
    assert {r.url for r in results} == {"https://x.com/a", "https://x.com/b"}


@pytest.mark.asyncio
async def test_dedup_skips_repeats():
    orch = FakeOrch()
    c = Crawler(orch, respect_robots=False)
    results = [r async for r in c.crawl(["https://x.com/a", "https://x.com/a"])]
    assert len(results) == 1
    assert orch.seen == ["https://x.com/a"]


@pytest.mark.asyncio
async def test_robots_blocks_url():
    orch = FakeOrch()

    class DenyAll:
        async def allowed(self, url):
            return False

    c = Crawler(orch, robots=DenyAll(), respect_robots=True)
    results = [r async for r in c.crawl(["https://x.com/blocked"])]
    assert results == []
    assert orch.seen == []


@pytest.mark.asyncio
async def test_failed_url_is_skipped_not_fatal():
    class FlakyOrch:
        async def scrape(self, url):
            if "bad" in url:
                raise BlockedError("all tiers failed", status=403)
            return ScrapeResult(url=url, markdown="ok", tier=1, status=200)

    c = Crawler(FlakyOrch(), respect_robots=False)
    results = [r async for r in c.crawl(["https://x.com/bad", "https://x.com/good"])]
    assert {r.url for r in results} == {"https://x.com/good"}
