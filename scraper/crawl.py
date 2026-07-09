import asyncio
from pathlib import Path
from urllib.parse import urlparse

from scraper.result import BlockedError
from scraper.ops.robots import RobotsPolicy
from scraper.ops.ratelimit import RateLimiter


class Crawler:
    """Drives an Orchestrator over many URLs with dedup, robots.txt, per-domain
    rate limiting, and bounded concurrency. Failures skip the URL rather than
    aborting the crawl. Yields ScrapeResults as they complete.

    Optional checkpointing: when checkpoint_path is set, every completed URL is
    appended to that file and reloaded on the next run, so a crawl that crashed
    (or was Ctrl-C'd) resumes without re-fetching what already succeeded."""

    def __init__(self, orchestrator, robots=None, rate_limiter=None,
                 respect_robots: bool = True, concurrency: int = 4,
                 min_interval_s: float = 1.0, respect_crawl_delay: bool = True,
                 checkpoint_path: str | None = None):
        self._orch = orchestrator
        self._robots = robots or RobotsPolicy()
        self._respect_robots = respect_robots
        self._respect_crawl_delay = respect_crawl_delay
        self._rate = rate_limiter or RateLimiter(min_interval_s=min_interval_s)
        self._sem = asyncio.Semaphore(concurrency)
        self._checkpoint_path = Path(checkpoint_path) if checkpoint_path else None
        # Seed dedup from the checkpoint so a resumed crawl skips completed URLs.
        self._seen: set[str] = set()
        if self._checkpoint_path and self._checkpoint_path.exists():
            self._seen = {
                line.strip()
                for line in self._checkpoint_path.read_text().splitlines()
                if line.strip()
            }

    def _record_done(self, url: str) -> None:
        if self._checkpoint_path:
            with self._checkpoint_path.open("a", encoding="utf-8") as f:
                f.write(url + "\n")

    async def _one(self, url: str):
        if url in self._seen:
            return None
        self._seen.add(url)  # in-flight dedup: don't start the same URL twice
        if self._respect_robots and not await self._robots.allowed(url):
            return None
        async with self._sem:
            domain = urlparse(url).netloc.lower()
            delay = self._robots.crawl_delay(url) if self._respect_crawl_delay else None
            await self._rate.acquire(domain, interval=delay)
            try:
                result = await self._orch.scrape(url)
            except BlockedError:
                return None
        # Persist only successful completions so failures retry on the next run.
        self._record_done(url)
        return result

    async def crawl(self, urls):
        tasks = [asyncio.create_task(self._one(u)) for u in urls]
        for task in asyncio.as_completed(tasks):
            result = await task
            if result is not None:
                yield result
