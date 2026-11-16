from scraper.tiers.tier1_stealth import StealthTier


class HttpTier(StealthTier):
    """Tier 0: Scrapling AsyncFetcher (curl_cffi). Plain HTTP with a Chrome
    TLS/HTTP2 fingerprint and matching headers, no browser process. Fastest and
    cheapest; can't run JS, so challenge pages and JS-rendered shells fail
    is_blocked() and escalate to tier 1. Binary docs and proxies are handled
    exactly as in tier 1."""

    tier = 0

    @staticmethod
    def _fetch_kwargs(proxy=None) -> dict:
        kwargs = {"impersonate": "chrome", "stealthy_headers": True}
        if proxy:
            kwargs["proxy"] = proxy
        return kwargs

    def _real_fetch(self, url: str, proxy=None):
        from scrapling.fetchers import AsyncFetcher
        return AsyncFetcher.get(url, **self._fetch_kwargs(proxy))
