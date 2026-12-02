import pytest
from scraper.tiers.tier0_http import HttpTier
from scraper.result import BlockedError


class FakeResp:
    def __init__(self, status, html, content_type="text/html", body=None):
        self.status = status
        self.html_content = html
        self.headers = {"content-type": content_type}
        self.body = body


def test_tier0_impersonates_chrome():
    kw = HttpTier._fetch_kwargs()
    assert kw["impersonate"] == "chrome"
    assert "solve_cloudflare" not in kw          # browser-only option
    assert HttpTier._fetch_kwargs("http://p1")["proxy"] == "http://p1"


@pytest.mark.asyncio
async def test_tier0_returns_tier0_result_on_good_page():
    good = "<html><body>" + "hello " * 200 + "</body></html>"
    r = await HttpTier(fetch_fn=lambda url: FakeResp(200, good)).fetch("https://x.com")
    assert r.tier == 0 and r.ok


@pytest.mark.asyncio
async def test_tier0_escalates_on_challenge_page():
    html = "<html><head><title>Just a moment...</title></head><body></body></html>"
    with pytest.raises(BlockedError) as e:
        await HttpTier(fetch_fn=lambda url: FakeResp(403, html)).fetch("https://x.com")
    assert "tier0" in e.value.reason


@pytest.mark.asyncio
async def test_tier0_escalates_on_js_shell():
    shell = "<html><body><div id=root></div><script>" + "x=1;" * 3000 + "</script></body></html>"
    with pytest.raises(BlockedError):
        await HttpTier(fetch_fn=lambda url: FakeResp(200, shell)).fetch("https://x.com")


NEXT_SHELL = ('<html><body><div id="__next"></div>'
              '<script id="__NEXT_DATA__" type="application/json">'
              '{"props":{"pageProps":{"title":"Hut list"}}}</script></body></html>')


@pytest.mark.asyncio
async def test_tier0_returns_embedded_data_for_js_shell():
    r = await HttpTier(fetch_fn=lambda url: FakeResp(200, NEXT_SHELL)).fetch("https://x.com")
    assert r.tier == 0
    assert r.meta["source"] == "embedded"
    assert r.json["next_data"]["props"]["pageProps"]["title"] == "Hut list"
    assert r.ok


@pytest.mark.asyncio
async def test_tier0_json_ld_alone_does_not_rescue():
    shell = ('<html><body><div id=root></div><script type="application/ld+json">'
             '{"@type":"Organization","name":"A"}</script></body></html>')
    with pytest.raises(BlockedError):
        await HttpTier(fetch_fn=lambda url: FakeResp(200, shell)).fetch("https://x.com")


def test_tier0_takes_proxy_but_ignores_browser_locale():
    # curl_cffi has no timezone; locale/timezone_id must not reach AsyncFetcher.get
    kw = HttpTier._fetch_kwargs("http://p1", locale="de-DE", timezone_id="Europe/Berlin")
    assert kw["proxy"] == "http://p1"
    assert "locale" not in kw and "timezone_id" not in kw


@pytest.mark.asyncio
async def test_tier0_does_not_retry_challenge_without_proxy():
    # tier 0 can't solve challenges, so a direct retry would only waste a request
    from scraper.ops.proxies import ProxyPool
    calls = []
    def fake(url, **kw):
        calls.append(kw)
        return FakeResp(403, '<html><head><title>Just a moment...</title></head>'
                             '<body><script>window._cf_chl_opt={}</script></body></html>')
    with pytest.raises(BlockedError):
        await HttpTier(fetch_fn=fake, proxy_pool=ProxyPool(["http://p1"])).fetch("https://x.com")
    assert len(calls) == 1


@pytest.mark.asyncio
async def test_tier0_escalates_short_page_that_asks_for_javascript():
    html = ("<html><body><header>" + "Menu item " * 12 + "</header>"
            "<p>Enable JavaScript to see products</p></body></html>")
    with pytest.raises(BlockedError) as e:
        await HttpTier(fetch_fn=lambda url: FakeResp(200, html)).fetch("https://x.com")
    assert e.value.verdict.value == "incomplete"


@pytest.mark.asyncio
async def test_tier1_accepts_same_page_after_rendering():
    from scraper.tiers.tier1_stealth import StealthTier
    html = ("<html><body><header>" + "Menu item " * 12 + "</header>"
            "<p>Enable JavaScript to see products</p></body></html>")
    r = await StealthTier(fetch_fn=lambda url: FakeResp(200, html)).fetch("https://x.com")
    assert r.ok
