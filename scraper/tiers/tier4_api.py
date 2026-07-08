from scraper.result import ScrapeResult, BlockedError


class ApiTier:
    """Tier 4: Firecrawl managed API. Outsources proxies + anti-bot for the
    hardest sites (IP-reputation / DataDome). Paid per call — final fallback."""

    tier = 4

    def __init__(self, scrape_fn=None, api_key: str | None = None):
        self._scrape_fn = scrape_fn
        self._api_key = api_key

    def _real_scrape(self, url: str):
        from firecrawl import Firecrawl
        app = Firecrawl(api_key=self._api_key)
        return app.scrape(url, formats=["markdown"])

    @staticmethod
    def _get(data, key, default=None):
        # Firecrawl's response supports both dict and attribute access; the
        # injected test fake is a plain dict. Handle both.
        if hasattr(data, "get"):
            return data.get(key, default)
        return getattr(data, key, default)

    async def fetch(self, url: str) -> ScrapeResult:
        data = (self._scrape_fn or self._real_scrape)(url)
        md = self._get(data, "markdown", "") or ""
        status = self._get(data, "statusCode", 200)
        if not md.strip():
            raise BlockedError("tier4 returned empty", status=status)
        return ScrapeResult(url=url, markdown=md, tier=self.tier, status=status)
