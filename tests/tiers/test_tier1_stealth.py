import pytest
from scraper.tiers.tier1_stealth import StealthTier
from scraper.result import BlockedError

class FakeResp:
    def __init__(self, status, html, content_type="text/html"):
        self.status = status
        self.html_content = html
        self.headers = {"content-type": content_type}

@pytest.mark.asyncio
async def test_tier1_returns_result_on_good_page():
    good = "<html><body>" + "hello " * 200 + "</body></html>"
    tier = StealthTier(fetch_fn=lambda url: FakeResp(200, good))
    r = await tier.fetch("https://x.com")
    assert r.tier == 1
    assert r.ok

@pytest.mark.asyncio
async def test_tier1_raises_blocked_on_403():
    tier = StealthTier(fetch_fn=lambda url: FakeResp(403, "nope"))
    with pytest.raises(BlockedError) as e:
        await tier.fetch("https://x.com")
    assert e.value.status == 403
