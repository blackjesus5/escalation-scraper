import inspect

from scraper.result import ScrapeResult, BlockedError
from scraper.detect import is_blocked, is_binary
from scraper.parse import html_to_markdown


class StealthTier:
    """Tier 1: Scrapling StealthyFetcher. Browser-grade TLS/HTTP2 fingerprint,
    no real browser process. Cheapest tier."""

    tier = 1

    def __init__(self, fetch_fn=None):
        # fetch_fn injectable for tests; real default wired lazily to avoid
        # importing scrapling at module load.
        self._fetch_fn = fetch_fn

    def _real_fetch(self, url: str):
        from scrapling.fetchers import StealthyFetcher
        # async_fetch is a classmethod — no instantiation. The sync .fetch() drives
        # Playwright's sync API, which raises inside a running asyncio loop, so use
        # the async variant here. Returns a Response exposing .status, .headers
        # (dict), .html_content, .css(), .get_all_text(). Returns a coroutine that
        # fetch() awaits below.
        return StealthyFetcher.async_fetch(url)

    async def fetch(self, url: str) -> ScrapeResult:
        fetch_fn = self._fetch_fn or self._real_fetch
        resp = fetch_fn(url)
        if inspect.isawaitable(resp):
            resp = await resp
        html = getattr(resp, "html_content", "") or ""
        status = getattr(resp, "status", 200)
        ct = resp.headers.get("content-type", "") if getattr(resp, "headers", None) else ""

        if is_binary(ct, url):
            # let orchestrator handle binaries; signal via meta
            return ScrapeResult(url=url, markdown="", tier=self.tier,
                                status=status, meta={"binary": True, "content_type": ct})

        if is_blocked(status, html):
            raise BlockedError(f"tier1 blocked (status={status})", status=status)

        return ScrapeResult(url=url, markdown=html_to_markdown(html),
                            tier=self.tier, status=status)
