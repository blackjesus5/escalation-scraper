import asyncio
from urllib.parse import urlparse

from scraper.result import BlockedError
from scraper.ops.robots import RobotsPolicy
from scraper.ops.ratelimit import RateLimiter


class Crawler:
    """Drives an Orchestrator over many URLs with dedup, robots.txt, per-domain
    rate limiting, and bounded concurrency. Failures skip the URL rather than
    aborting the crawl. Yields ScrapeResults as they complete."""

    def __init__(self, orchestrator, robots=None, rate_limiter=None,
                 respect_robots: bool = True, concurrency: int = 4,
                 min_interval_s: float = 1.0):
        self._orch = orchestrator
        self._robots = robots or RobotsPolicy()
        self._respect_robots = respect_robots
        self._rate = rate_limiter or RateLimiter(min_interval_s=min_interval_s)
        self._sem = asyncio.Semaphore(concurrency)
        self._seen: set[str] = set()

    async def _one(self, url: str):
        if url in self._seen:
            return None
        self._seen.add(url)
        if self._respect_robots and not await self._robots.allowed(url):
            return None
        async with self._sem:
            await self._rate.acquire(urlparse(url).netloc.lower())
            try:
                return await self._orch.scrape(url)
            except BlockedError:
                return None

    async def crawl(self, urls):
        tasks = [asyncio.create_task(self._one(u)) for u in urls]
        for task in asyncio.as_completed(tasks):
            result = await task
            if result is not None:
                yield result
