import json
import urllib.request

from scraper.result import ScrapeResult, BlockedError

FIRECRAWL_SCRAPE_URL = "https://api.firecrawl.dev/v2/scrape"


class ApiTier:
    """Tier 4: Firecrawl managed API. Outsources proxies + anti-bot for the
    hardest sites (IP-reputation / DataDome). Final fallback.

    With an API key, uses the Firecrawl SDK (proxies, higher limits). Without
    one, falls back to the keyless free tier over REST (rate-limited) so the
    tier is still usable for free."""

    tier = 4
    # shortcut: Firecrawl bills credits on a plan, not per-call USD, so it is not
    # counted against SCRAPER_MAX_SPEND_USD; give it a cost if you pay per page.
    cost_usd = 0.0

    def __init__(self, scrape_fn=None, api_key: str | None = None):
        self._scrape_fn = scrape_fn
        self._api_key = api_key

    def _real_scrape(self, url: str):
        if self._api_key:
            from firecrawl import Firecrawl
            app = Firecrawl(api_key=self._api_key)
            return app.scrape(url, formats=["markdown"])
        return self._keyless_scrape(url)

    def _keyless_scrape(self, url: str):
        # Firecrawl's keyless free tier: same REST endpoint, no Authorization header.
        req = urllib.request.Request(
            FIRECRAWL_SCRAPE_URL,
            data=json.dumps({"url": url, "formats": ["markdown"]}).encode(),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=60) as resp:
            body = json.load(resp)
        # REST nests the document under "data"; SDK returns it directly.
        return body.get("data", body)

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
        # Firecrawl exposes HTTP status under .metadata.statusCode; older/simple
        # shapes put it top-level. Try top-level, then metadata.
        status = self._get(data, "statusCode", None)
        if status is None:
            metadata = self._get(data, "metadata", None)
            if metadata is not None:
                status = self._get(metadata, "statusCode", None)
        if status is None:
            status = 200
        if not md.strip():
            raise BlockedError("tier4 returned empty", status=status)
        return ScrapeResult(url=url, markdown=md, tier=self.tier, status=status)
