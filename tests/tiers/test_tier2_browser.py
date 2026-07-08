import pytest
from scraper.tiers.tier2_browser import BrowserTier
from scraper.result import BlockedError


@pytest.mark.asyncio
async def test_tier2_returns_rendered_html():
    good = "<html><body>" + "rendered " * 200 + "</body></html>"
    tier = BrowserTier(render_fn=lambda url: (200, good))
    r = await tier.fetch("https://x.com")
    assert r.tier == 2
    assert r.ok


@pytest.mark.asyncio
async def test_tier2_raises_blocked_on_challenge():
    tier = BrowserTier(render_fn=lambda url: (200, "<title>Just a moment...</title>"))
    with pytest.raises(BlockedError):
        await tier.fetch("https://x.com")
