import pytest
from scraper.ops.proxies import ProxyPool
from scraper.tiers.tier1_stealth import StealthTier
from scraper.result import BlockedError

class FakeResp:
    def __init__(self, status, html, content_type="text/html", body=None):
        self.status = status
        self.html_content = html
        self.headers = {"content-type": content_type}
        self.body = body

@pytest.mark.asyncio
async def test_tier1_returns_result_on_good_page():
    good = "<html><body>" + "hello " * 200 + "</body></html>"
    tier = StealthTier(fetch_fn=lambda url: FakeResp(200, good))
    r = await tier.fetch("https://x.com")
    assert r.tier == 1
    assert r.ok

@pytest.mark.asyncio
async def test_tier1_converts_binary_via_injected_converter():
    resp = FakeResp(200, "", content_type="application/pdf", body=b"%PDF-1.4 fake")
    tier = StealthTier(
        fetch_fn=lambda url: resp,
        convert_bytes_fn=lambda raw, hint: "# Converted PDF",
    )
    r = await tier.fetch("https://x.com/doc.pdf")
    assert r.tier == 1
    assert r.markdown == "# Converted PDF"
    assert r.meta["binary"] is True
    assert r.ok is True

@pytest.mark.asyncio
async def test_tier1_raises_blocked_on_403():
    tier = StealthTier(fetch_fn=lambda url: FakeResp(403, "nope"))
    with pytest.raises(BlockedError) as e:
        await tier.fetch("https://x.com")
    assert e.value.status == 403


@pytest.mark.asyncio
async def test_tier1_carries_source_html():
    good = "<html><body>" + "hello " * 200 + "</body></html>"
    tier = StealthTier(fetch_fn=lambda url: FakeResp(200, good))
    r = await tier.fetch("https://x.com")
    assert r.html is not None and "hello" in r.html


@pytest.mark.asyncio
async def test_tier1_passes_proxy_to_fetch():
    captured = {}
    def fake(url, **kw):
        captured.update(kw)
        return FakeResp(200, "<html><body>" + "hi " * 200 + "</body></html>")
    tier = StealthTier(fetch_fn=fake, proxy_pool=ProxyPool(["http://p1#de"]))
    await tier.fetch("https://x.com")
    assert captured == {"proxy": "http://p1", "locale": "de-DE", "timezone_id": "Europe/Berlin"}


def test_tier1_enables_cloudflare_solver():
    assert StealthTier._fetch_kwargs()["solve_cloudflare"] is True
    assert StealthTier._fetch_kwargs("http://p1")["proxy"] == "http://p1"
    assert "proxy" not in StealthTier._fetch_kwargs()


def test_tier1_passes_locale_and_timezone_to_browser():
    kw = StealthTier._fetch_kwargs("http://p1", locale="de-DE", timezone_id="Europe/Berlin")
    assert kw["locale"] == "de-DE" and kw["timezone_id"] == "Europe/Berlin"
    assert "locale" not in StealthTier._fetch_kwargs()


@pytest.mark.asyncio
async def test_tier1_accepts_solved_page_despite_stale_cf_header():
    # Scrapling keeps the challenge response's headers after solve_cloudflare.
    html = "<html><body><h1>Protected page</h1><p>" + "real content " * 20 + "</p></body></html>"
    resp = FakeResp(200, html)
    resp.headers["cf-mitigated"] = "challenge"
    r = await StealthTier(fetch_fn=lambda url: resp).fetch("https://x.com")
    assert r.ok


from scraper.gate import Verdict


@pytest.mark.asyncio
async def test_tier1_rate_limit_carries_verdict_and_retry_after():
    resp = FakeResp(429, "<html><body>slow down</body></html>")
    resp.headers["Retry-After"] = "7"
    with pytest.raises(BlockedError) as e:
        await StealthTier(fetch_fn=lambda url: resp).fetch("https://x.com")
    assert e.value.verdict is Verdict.RATE_LIMITED
    assert e.value.retry_after == 7.0


@pytest.mark.asyncio
async def test_tier1_challenge_verdict():
    html = "<html><head><title>Just a moment...</title></head></html>"
    with pytest.raises(BlockedError) as e:
        await StealthTier(fetch_fn=lambda url: FakeResp(403, html)).fetch("https://x.com")
    assert e.value.verdict is Verdict.CHALLENGE
    assert "tier1" in e.value.reason


@pytest.mark.asyncio
async def test_tier1_uses_one_profile_dir_per_site(tmp_path):
    captured = []
    def fake(url, **kw):
        captured.append(kw.get("user_data_dir"))
        return FakeResp(200, "<html><body>" + "hi " * 200 + "</body></html>")
    tier = StealthTier(fetch_fn=fake, profile_dir=str(tmp_path))
    await tier.fetch("https://www.reddit.com/a")
    await tier.fetch("https://old.reddit.com/b")
    await tier.fetch("https://x.com/")
    assert captured == [str(tmp_path / "reddit.com")] * 2 + [str(tmp_path / "x.com")]


def test_tier1_passes_profile_to_browser():
    assert StealthTier._fetch_kwargs(user_data_dir="/p")["user_data_dir"] == "/p"
    assert "user_data_dir" not in StealthTier._fetch_kwargs()


@pytest.mark.asyncio
async def test_tier1_same_site_fetches_do_not_share_profile_at_once(tmp_path):
    import asyncio
    running, overlap = set(), []
    async def fake(url, **kw):
        d = kw["user_data_dir"]
        if d in running:
            overlap.append(d)          # Chromium refuses a profile already open
        running.add(d)
        await asyncio.sleep(0.01)
        running.discard(d)
        return FakeResp(200, "<html><body>" + "hi " * 200 + "</body></html>")
    tier = StealthTier(fetch_fn=fake, profile_dir=str(tmp_path))
    await asyncio.gather(*(tier.fetch(f"https://x.com/{i}") for i in range(3)),
                         tier.fetch("https://y.com/"))
    assert overlap == []


CHALLENGE = ('<html><head><title>Just a moment...</title></head><body>'
             '<script>window._cf_chl_opt={}</script></body></html>')
GOOD = "<html><body>" + "hi " * 200 + "</body></html>"


def scripted(*pages):
    calls = []
    def fake(url, **kw):
        calls.append(kw)
        status, html = pages[len(calls) - 1]
        return FakeResp(status, html)
    return fake, calls


@pytest.mark.asyncio
async def test_tier1_retries_without_proxy_when_challenge_fails_through_it(tmp_path):
    fake, calls = scripted((403, CHALLENGE), (200, GOOD))
    tier = StealthTier(fetch_fn=fake, proxy_pool=ProxyPool(["http://p1#de"]),
                       profile_dir=str(tmp_path))
    r = await tier.fetch("https://x.com")
    assert r.ok and r.meta["proxy"] == "skipped after challenge"
    assert calls[0]["proxy"] == "http://p1"
    assert "proxy" not in calls[1] and "locale" not in calls[1] and "timezone_id" not in calls[1]
    assert calls[1]["user_data_dir"] == calls[0]["user_data_dir"]


@pytest.mark.asyncio
async def test_tier1_without_proxy_does_not_retry_challenge():
    fake, calls = scripted((403, CHALLENGE), (200, GOOD))
    with pytest.raises(BlockedError):
        await StealthTier(fetch_fn=fake).fetch("https://x.com")
    assert len(calls) == 1


@pytest.mark.asyncio
async def test_tier1_direct_retry_that_also_fails_raises_challenge():
    fake, calls = scripted((403, CHALLENGE), (403, CHALLENGE))
    with pytest.raises(BlockedError) as e:
        await StealthTier(fetch_fn=fake, proxy_pool=ProxyPool(["http://p1"])).fetch("https://x.com")
    assert len(calls) == 2 and e.value.verdict.value == "challenge"


@pytest.mark.asyncio
async def test_tier1_retries_without_proxy_when_proxied_fetch_raises():
    calls = []
    def fake(url, **kw):
        calls.append(kw)
        if "proxy" in kw:
            raise RuntimeError("Page.content: Unable to retrieve content because the page is navigating")
        return FakeResp(200, GOOD)
    r = await StealthTier(fetch_fn=fake, proxy_pool=ProxyPool(["http://p1"])).fetch("https://x.com")
    assert r.ok and r.meta["proxy"] == "skipped after error"
    assert len(calls) == 2


@pytest.mark.asyncio
async def test_tier1_error_without_proxy_still_raises():
    def fake(url, **kw):
        raise RuntimeError("boom")
    with pytest.raises(RuntimeError):
        await StealthTier(fetch_fn=fake).fetch("https://x.com")
