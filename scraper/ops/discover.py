"""Find a site's pages without crawling listing pages, and fall back to the
Internet Archive when every tier fails.

    python -m scraper --discover example.com > urls.txt
    python -m scraper --discover example.com | python -m scraper --crawl -
    python -m scraper https://example.com/gone --wayback"""
import gzip
import json
import xml.etree.ElementTree as ET
from urllib.parse import quote, urlparse

from scraper.gate import Verdict, classify
from scraper.ops.proxies import site_key
from scraper.parse import html_to_markdown
from scraper.result import ScrapeResult

SITEMAP_PATHS = ("/sitemap.xml", "/sitemap_index.xml")
FEED_PATHS = ("/feed/", "/rss", "/atom.xml")
MAX_SITEMAPS = 50          # sitemap files read per site (indexes can nest)


async def _default_fetch(url: str) -> tuple[int, bytes]:
    from scrapling.fetchers import AsyncFetcher
    try:
        r = await AsyncFetcher.get(url, impersonate="chrome", stealthy_headers=True)
        return r.status, r.body or b""
    except Exception:
        return 0, b""


def _local(tag) -> str:
    return tag.rsplit("}", 1)[-1] if isinstance(tag, str) else ""


def parse_xml(body: bytes) -> tuple[str, list[str]]:
    """Sitemap, sitemap index, RSS or Atom -> ("index", sitemap URLs) or
    ("urls", page URLs). Anything else -> ("urls", [])."""
    if body[:2] == b"\x1f\x8b":
        try:
            body = gzip.decompress(body)
        except OSError:
            return "urls", []
    try:
        root = ET.fromstring(body)   # expat in Python 3.11 refuses entity-expansion bombs
    except ET.ParseError:
        return "urls", []
    kind = "index" if _local(root.tag) == "sitemapindex" else "urls"
    out = []
    for el in root.iter():
        name = _local(el.tag)
        if name == "loc" and el.text:
            out.append(el.text.strip())
        elif name == "link":
            if el.get("href") and el.get("rel", "alternate") == "alternate":
                out.append(el.get("href").strip())          # Atom
            elif el.text and el.text.strip().startswith("http"):
                out.append(el.text.strip())                 # RSS
    return kind, out


def _base(site: str) -> str:
    if "://" not in site:
        site = "https://" + site
    p = urlparse(site)
    return f"{p.scheme}://{p.netloc}"


async def discover(site: str, fetch=None, limit: int = 1000) -> list[str]:
    """Page URLs of a site from robots.txt Sitemap lines, the usual sitemap
    paths (following indexes) and the usual feed paths. Same site only
    (subdomains included), deduplicated, in the order found."""
    fetch = fetch or _default_fetch
    base = _base(site)
    home = site_key(base)
    status, robots = await fetch(base + "/robots.txt")
    sitemaps = []
    if status == 200:
        for line in robots.decode("utf-8", "replace").splitlines():
            if line.lower().startswith("sitemap:"):
                sitemaps.append(line.split(":", 1)[1].strip())
    sitemaps += [base + p for p in SITEMAP_PATHS]

    found: dict[str, None] = {}          # ordered set
    seen: set[str] = set()

    def keep(urls):
        for u in urls:
            if len(found) >= limit:
                return
            if site_key(u) == home:
                found.setdefault(u, None)

    while sitemaps and len(seen) < MAX_SITEMAPS and len(found) < limit:
        sm = sitemaps.pop(0)
        if sm in seen:
            continue
        seen.add(sm)
        status, body = await fetch(sm)
        if status != 200:
            continue
        kind, urls = parse_xml(body)
        if kind == "index":
            sitemaps += urls
        else:
            keep(urls)
    for path in FEED_PATHS:
        if len(found) >= limit:
            break
        status, body = await fetch(base + path)
        if status == 200:
            keep(parse_xml(body)[1])
    return list(found)


async def wayback_fetch(url: str, fetch=None) -> ScrapeResult | None:
    """The Internet Archive's closest snapshot of url, as the original HTML
    (the id_ form, without the archive's toolbar). None if there is no snapshot
    or it is itself a block/challenge page."""
    fetch = fetch or _default_fetch
    status, body = await fetch("https://archive.org/wayback/available?url=" + quote(url, safe=""))
    if status != 200:
        return None
    try:
        snap = json.loads(body).get("archived_snapshots", {}).get("closest") or {}
    except ValueError:
        return None
    ts = snap.get("timestamp")
    if not snap.get("available") or not ts:
        return None
    status, page = await fetch(f"https://web.archive.org/web/{ts}id_/{url}")
    html = page.decode("utf-8", "replace")
    if status != 200 or classify(status, html, ran_js=False)[0] is not Verdict.OK:
        return None
    # tier -1: not a ladder tier; meta.source says where it came from.
    return ScrapeResult(url=url, markdown=html_to_markdown(html), tier=-1, status=200,
                        html=html, meta={"source": "wayback", "timestamp": ts})
