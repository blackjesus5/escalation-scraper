from scraper.parse import APP_DATA_KEYS, embedded_to_markdown, extract_embedded
from scraper.result import ScrapeResult
from scraper.tiers.tier1_stealth import StealthTier


class HttpTier(StealthTier):
    """Tier 0: Scrapling AsyncFetcher (curl_cffi). Plain HTTP with a Chrome
    TLS/HTTP2 fingerprint and matching headers, no browser process. Fastest and
    cheapest; can't run JS, so challenge pages and JS-rendered shells fail
    is_blocked() and escalate to tier 1. Binary docs and proxies are handled
    exactly as in tier 1."""

    tier = 0
    direct_on_challenge = False   # can't solve challenges at all; escalate instead
    runs_js = False               # plain HTTP: a page asking for JavaScript is a shell

    @staticmethod
    def _fetch_kwargs(proxy=None, locale=None, timezone_id=None) -> dict:
        # shortcut: no browser, so no timezone; Accept-Language is not matched to
        # the proxy's locale either. Add a header if a site checks it at tier 0.
        kwargs = {"impersonate": "chrome", "stealthy_headers": True}
        if proxy:
            kwargs["proxy"] = proxy
        return kwargs

    def _real_fetch(self, url: str, **ident):
        from scrapling.fetchers import AsyncFetcher
        return AsyncFetcher.get(url, **self._fetch_kwargs(**ident))

    def _on_incomplete(self, url: str, status: int, html: str) -> ScrapeResult | None:
        # JS-rendered shells often ship their data in the HTML; read it instead
        # of starting a browser. JSON-LD alone is too generic to count.
        data = extract_embedded(html)
        if not data or not any(k in data for k in APP_DATA_KEYS):
            return None
        return ScrapeResult(url=url, markdown=embedded_to_markdown(data), tier=self.tier,
                            status=status, json=data, html=html, meta={"source": "embedded"})
