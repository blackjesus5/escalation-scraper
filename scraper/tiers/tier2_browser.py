from scraper.tiers.tier1_stealth import StealthTier


class BrowserTier(StealthTier):
    """Tier 2: the same Scrapling stealth fetch as tier 1, but driving the
    installed Google Chrome (real_chrome=True) instead of the bundled Chromium.
    A real Chrome build has a fingerprint sites see every day, so it gets a
    second chance where tier 1 was blocked. Proxies, per-site profiles (kept
    in their own folder: Chrome and Chromium profiles don't mix), the
    Cloudflare solver and XHR capture all work as in tier 1. Needs Google
    Chrome installed (not in the Docker image, where this tier errors and the
    ladder moves on)."""

    tier = 2

    @staticmethod
    def _fetch_kwargs(*args, **ident) -> dict:
        kwargs = StealthTier._fetch_kwargs(*args, **ident)
        kwargs["real_chrome"] = True
        return kwargs

    def _real_fetch(self, url: str, **ident):
        from scrapling.fetchers import StealthyFetcher
        return StealthyFetcher.async_fetch(url, **self._fetch_kwargs(**ident))
