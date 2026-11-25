import zlib
from urllib.parse import urlparse

# Proxy country -> browser locale and timezone, so the page sees one consistent
# identity (IP country = Accept-Language = clock). Countries not listed get the
# proxy only.
# shortcut: one timezone per country (US = New York even for an LA proxy); add a
# per-entry timezone if a site checks the city.
COUNTRY_IDENTITY = {
    "us": ("en-US", "America/New_York"), "ca": ("en-CA", "America/Toronto"),
    "gb": ("en-GB", "Europe/London"), "ie": ("en-IE", "Europe/Dublin"),
    "de": ("de-DE", "Europe/Berlin"), "ch": ("de-CH", "Europe/Zurich"),
    "at": ("de-AT", "Europe/Vienna"), "fr": ("fr-FR", "Europe/Paris"),
    "es": ("es-ES", "Europe/Madrid"), "it": ("it-IT", "Europe/Rome"),
    "nl": ("nl-NL", "Europe/Amsterdam"), "pl": ("pl-PL", "Europe/Warsaw"),
    "pt": ("pt-PT", "Europe/Lisbon"), "se": ("sv-SE", "Europe/Stockholm"),
    "au": ("en-AU", "Australia/Sydney"), "jp": ("ja-JP", "Asia/Tokyo"),
    "br": ("pt-BR", "America/Sao_Paulo"), "in": ("en-IN", "Asia/Kolkata"),
}


def site_key(url: str) -> str:
    # shortcut: last two host labels, so www./old.reddit.com share a proxy; all
    # .co.uk-style sites share one too, which only reduces spread.
    host = urlparse(url).hostname or ""
    return ".".join(host.split(".")[-2:])


class ProxyPool:
    """Sticky proxies from SCRAPER_PROXIES. Each site always gets the same proxy
    (chosen by a hash of its domain, so it is stable across runs) until rotate()
    moves it on after an IP ban. An entry may end in "#cc", the proxy's country,
    which sets the browser's locale and timezone. Empty pool -> {} (direct)."""

    def __init__(self, entries: list[str]):
        self._proxies: list[tuple[str, str]] = []
        for e in entries:
            url, _, cc = e.partition("#")
            self._proxies.append((url, cc.strip().lower()))
        self._shift: dict[str, int] = {}   # rotations per site, this run only

    def _index(self, site: str) -> int:
        return (zlib.crc32(site.encode()) + self._shift.get(site, 0)) % len(self._proxies)

    def identity(self, url: str) -> dict:
        if not self._proxies:
            return {}
        proxy, cc = self._proxies[self._index(site_key(url))]
        ident = {"proxy": proxy}
        if cc in COUNTRY_IDENTITY:
            ident["locale"], ident["timezone_id"] = COUNTRY_IDENTITY[cc]
        return ident

    def rotate(self, url: str) -> bool:
        """Move this site to the next proxy. False when there is no other one."""
        if len(self._proxies) < 2:
            return False
        site = site_key(url)
        self._shift[site] = self._shift.get(site, 0) + 1
        return True
