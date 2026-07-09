from urllib.parse import urlparse, urlunparse
from urllib.robotparser import RobotFileParser

USER_AGENT = "escalation-scraper"


class RobotsPolicy:
    """Per-domain robots.txt gate. Fetches and caches each domain's robots once;
    a missing/unfetchable robots.txt is treated as allow-all (standard convention)."""

    def __init__(self, fetch_fn=None, user_agent: str = USER_AGENT):
        self._fetch_fn = fetch_fn
        self._ua = user_agent
        self._cache: dict[str, RobotFileParser | None] = {}

    def _robots_url(self, url: str) -> str:
        p = urlparse(url)
        return urlunparse((p.scheme, p.netloc, "/robots.txt", "", "", ""))

    async def _default_fetch(self, robots_url: str):
        import urllib.request
        try:
            with urllib.request.urlopen(robots_url, timeout=10) as r:
                return r.read().decode("utf-8", "replace")
        except Exception:
            return None

    async def allowed(self, url: str) -> bool:
        domain = urlparse(url).netloc.lower()
        if domain not in self._cache:
            robots_url = self._robots_url(url)
            if self._fetch_fn is not None:
                text = self._fetch_fn(robots_url)
            else:
                text = await self._default_fetch(robots_url)
            if text is None:
                self._cache[domain] = None
            else:
                rp = RobotFileParser()
                rp.parse(text.splitlines())
                self._cache[domain] = rp
        rp = self._cache[domain]
        if rp is None:
            return True
        return rp.can_fetch(self._ua, url)

    def crawl_delay(self, url: str) -> float | None:
        """The domain's robots.txt Crawl-delay for our user agent, in seconds,
        or None if unset/unknown. Only meaningful after allowed() has fetched
        robots for this domain (the Crawler calls allowed() first)."""
        domain = urlparse(url).netloc.lower()
        rp = self._cache.get(domain)
        if rp is None:
            return None
        delay = rp.crawl_delay(self._ua)
        return float(delay) if delay is not None else None
