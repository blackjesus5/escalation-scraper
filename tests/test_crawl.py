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


@pytest.mark.asyncio
async def test_checkpoint_resume_skips_completed(tmp_path):
    ckpt = tmp_path / "ckpt"
    # first run completes /a
    orch1 = FakeOrch()
    c1 = Crawler(orch1, respect_robots=False, checkpoint_path=str(ckpt))
    _ = [r async for r in c1.crawl(["https://x.com/a"])]
    assert orch1.seen == ["https://x.com/a"]
    assert ckpt.exists()

    # second run with same checkpoint: /a skipped, only /b fetched
    orch2 = FakeOrch()
    c2 = Crawler(orch2, respect_robots=False, checkpoint_path=str(ckpt))
    results = [r async for r in c2.crawl(["https://x.com/a", "https://x.com/b"])]
    assert orch2.seen == ["https://x.com/b"]
    assert {r.url for r in results} == {"https://x.com/b"}


@pytest.mark.asyncio
async def test_failed_url_not_checkpointed(tmp_path):
    ckpt = tmp_path / "ckpt"

    class FlakyOrch:
        async def scrape(self, url):
            if "bad" in url:
                raise BlockedError("failed", status=403)
            return ScrapeResult(url=url, markdown="ok", tier=1, status=200)

    c = Crawler(FlakyOrch(), respect_robots=False, checkpoint_path=str(ckpt))
    _ = [r async for r in c.crawl(["https://x.com/bad", "https://x.com/good"])]
    done = set(ckpt.read_text().split())
    assert done == {"https://x.com/good"}  # failed URL absent -> retried next run


@pytest.mark.asyncio
async def test_crawl_delay_applied_to_rate_limiter():
    orch = FakeOrch()
    acquired = []

    class SpyRate:
        async def acquire(self, domain, interval=None):
            acquired.append((domain, interval))

    class Robots7:
        async def allowed(self, url):
            return True
        def crawl_delay(self, url):
            return 7.0

    c = Crawler(orch, robots=Robots7(), rate_limiter=SpyRate(),
                respect_robots=True, respect_crawl_delay=True)
    _ = [r async for r in c.crawl(["https://x.com/a"])]
    assert acquired == [("x.com", 7.0)]
