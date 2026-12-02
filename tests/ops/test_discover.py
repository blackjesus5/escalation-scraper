import gzip
import json

import pytest

from scraper.ops.discover import discover, parse_xml, wayback_fetch

SITEMAP = b"""<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url><loc>https://x.com/a</loc></url>
  <url><loc> https://x.com/b </loc></url>
</urlset>"""

INDEX = b"""<?xml version="1.0"?>
<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <sitemap><loc>https://x.com/posts.xml.gz</loc></sitemap>
</sitemapindex>"""

RSS = b"""<rss version="2.0"><channel><title>Blog</title>
  <item><link>https://x.com/post-1</link></item>
  <item><link>https://x.com/post-2</link></item></channel></rss>"""

ATOM = b"""<feed xmlns="http://www.w3.org/2005/Atom">
  <entry><link rel="alternate" href="https://x.com/atom-1"/></entry>
  <entry><link href="https://x.com/atom-2"/></entry></feed>"""


def fake_fetch(pages):
    calls = []

    async def fetch(url):
        calls.append(url)
        return pages.get(url, (404, b""))
    return fetch, calls


def test_parse_sitemap_index_rss_atom():
    assert parse_xml(SITEMAP) == ("urls", ["https://x.com/a", "https://x.com/b"])
    assert parse_xml(INDEX) == ("index", ["https://x.com/posts.xml.gz"])
    assert parse_xml(RSS) == ("urls", ["https://x.com/post-1", "https://x.com/post-2"])
    assert parse_xml(ATOM) == ("urls", ["https://x.com/atom-1", "https://x.com/atom-2"])
    assert parse_xml(b"<html><body>not xml") == ("urls", [])
    assert parse_xml(gzip.compress(SITEMAP))[1] == ["https://x.com/a", "https://x.com/b"]


@pytest.mark.asyncio
async def test_discover_follows_robots_sitemaps_indexes_and_feeds():
    fetch, calls = fake_fetch({
        "https://x.com/robots.txt": (200, b"User-agent: *\nSitemap: https://x.com/index.xml\n"),
        "https://x.com/index.xml": (200, INDEX),
        "https://x.com/posts.xml.gz": (200, gzip.compress(SITEMAP)),
        "https://x.com/sitemap.xml": (200, SITEMAP),          # same URLs again: deduped
        "https://x.com/feed/": (200, RSS),
    })
    urls = await discover("x.com", fetch=fetch)
    assert urls == ["https://x.com/a", "https://x.com/b", "https://x.com/post-1", "https://x.com/post-2"]


@pytest.mark.asyncio
async def test_discover_keeps_same_site_and_respects_limit():
    other = b"""<urlset><url><loc>https://cdn.other.com/z</loc></url>
      <url><loc>https://blog.x.com/1</loc></url><url><loc>https://x.com/2</loc></url></urlset>"""
    fetch, _ = fake_fetch({"https://x.com/sitemap.xml": (200, other)})
    assert await discover("https://x.com/", fetch=fetch) == ["https://blog.x.com/1", "https://x.com/2"]
    assert await discover("https://x.com/", fetch=fetch, limit=1) == ["https://blog.x.com/1"]


@pytest.mark.asyncio
async def test_discover_stops_on_sitemap_loops():
    loop = b"<sitemapindex><sitemap><loc>https://x.com/sitemap.xml</loc></sitemap></sitemapindex>"
    fetch, calls = fake_fetch({"https://x.com/sitemap.xml": (200, loop)})
    assert await discover("x.com", fetch=fetch) == []
    assert calls.count("https://x.com/sitemap.xml") == 1


@pytest.mark.asyncio
async def test_wayback_fetches_raw_snapshot():
    lookup = {"archived_snapshots": {"closest": {
        "available": True, "status": "200", "timestamp": "20251101120000",
        "url": "http://web.archive.org/web/20251101120000/https://x.com/a"}}}
    page = b"<html><body>" + b"archived words " * 30 + b"</body></html>"
    fetch, calls = fake_fetch({
        "https://archive.org/wayback/available?url=https%3A%2F%2Fx.com%2Fa": (200, json.dumps(lookup).encode()),
        "https://web.archive.org/web/20251101120000id_/https://x.com/a": (200, page),
    })
    r = await wayback_fetch("https://x.com/a", fetch=fetch)
    assert r.ok and "archived words" in r.markdown
    assert r.meta == {"source": "wayback", "timestamp": "20251101120000"}


@pytest.mark.asyncio
async def test_wayback_without_snapshot_or_with_bad_snapshot_is_none():
    fetch, _ = fake_fetch({
        "https://archive.org/wayback/available?url=https%3A%2F%2Fx.com%2Fa":
            (200, b'{"archived_snapshots": {}}')})
    assert await wayback_fetch("https://x.com/a", fetch=fetch) is None
    lookup = {"archived_snapshots": {"closest": {"available": True, "timestamp": "1"}}}
    fetch, _ = fake_fetch({
        "https://archive.org/wayback/available?url=https%3A%2F%2Fx.com%2Fa": (200, json.dumps(lookup).encode()),
        "https://web.archive.org/web/1id_/https://x.com/a": (200, b"<title>Just a moment...</title>")})
    assert await wayback_fetch("https://x.com/a", fetch=fetch) is None
