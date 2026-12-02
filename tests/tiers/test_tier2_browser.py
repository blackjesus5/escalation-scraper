import json

import pytest

from scraper.gate import Verdict
from scraper.ops.proxies import ProxyPool
from scraper.result import BlockedError
from scraper.tiers.tier1_stealth import StealthTier
from scraper.tiers.tier2_browser import BrowserTier

GOOD = "<html><body>" + "rendered " * 200 + "</body></html>"


class FakeResp:
    def __init__(self, status, html, captured_xhr=()):
        self.status = status
        self.html_content = html
        self.headers = {"content-type": "text/html"}
        self.captured_xhr = list(captured_xhr)


class FakeXhr:
    def __init__(self, url, body, content_type="application/json", status=200):
        self.url, self.status = url, status
        self.headers = {"content-type": content_type}
        self.body = body.encode() if isinstance(body, str) else body


def test_tier2_drives_installed_chrome():
    kw = BrowserTier._fetch_kwargs("http://p1", locale="de-DE")
    assert kw["real_chrome"] is True
    assert kw["solve_cloudflare"] is True and kw["proxy"] == "http://p1"
    assert "real_chrome" not in StealthTier._fetch_kwargs()


@pytest.mark.asyncio
async def test_tier2_returns_rendered_html():
    r = await BrowserTier(fetch_fn=lambda url, **kw: FakeResp(200, GOOD)).fetch("https://x.com")
    assert r.tier == 2 and r.ok


@pytest.mark.asyncio
async def test_tier2_raises_blocked_on_challenge():
    tier = BrowserTier(fetch_fn=lambda url, **kw: FakeResp(200, "<title>Just a moment...</title>"))
    with pytest.raises(BlockedError):
        await tier.fetch("https://x.com")


@pytest.mark.asyncio
async def test_tier2_ip_block_verdict():
    html = '<html><body><span class="cf-error-code">1006</span> Access denied</body></html>'
    with pytest.raises(BlockedError) as e:
        await BrowserTier(fetch_fn=lambda url, **kw: FakeResp(403, html)).fetch("https://x.com")
    assert e.value.verdict is Verdict.BLOCKED_IP


@pytest.mark.asyncio
async def test_tier2_shares_proxy_and_profile_handling(tmp_path):
    seen = {}
    def fake(url, **kw):
        seen.update(kw)
        return FakeResp(200, GOOD)
    tier = BrowserTier(fetch_fn=fake, proxy_pool=ProxyPool(["http://p1#us"]),
                       profile_dir=str(tmp_path))
    await tier.fetch("https://www.x.com/a")
    assert seen["proxy"] == "http://p1" and seen["timezone_id"] == "America/New_York"
    assert seen["user_data_dir"] == str(tmp_path / "x.com")


@pytest.mark.asyncio
async def test_xhr_capture_keeps_json_responses_only():
    xhrs = [FakeXhr("https://x.com/api/products", json.dumps({"items": [1, 2]})),
            FakeXhr("https://x.com/track", "ok", content_type="text/plain"),
            FakeXhr("https://x.com/api/bad", "{not json")]
    seen = {}
    def fake(url, **kw):
        seen.update(kw)
        return FakeResp(200, GOOD, xhrs)
    r = await BrowserTier(fetch_fn=fake, capture_xhr=True).fetch("https://x.com")
    assert seen["capture_xhr"]                       # pattern passed to Scrapling
    assert r.meta["xhr"] == [{"url": "https://x.com/api/products", "status": 200,
                              "json": {"items": [1, 2]}}]


@pytest.mark.asyncio
async def test_xhr_capture_is_capped():
    xhrs = [FakeXhr(f"https://x.com/api/{i}", "{}") for i in range(50)]
    xhrs.append(FakeXhr("https://x.com/api/huge", json.dumps({"x": "a" * 2_000_000})))
    r = await StealthTier(fetch_fn=lambda url, **kw: FakeResp(200, GOOD, xhrs),
                          capture_xhr=True).fetch("https://x.com")
    assert len(r.meta["xhr"]) == 20


@pytest.mark.asyncio
async def test_no_xhr_capture_by_default():
    seen = {}
    def fake(url, **kw):
        seen.update(kw)
        return FakeResp(200, GOOD, [FakeXhr("https://x.com/api", "{}")])
    r = await BrowserTier(fetch_fn=fake).fetch("https://x.com")
    assert "capture_xhr" not in seen and "xhr" not in r.meta
