import pytest
from scraper.orchestrator import Orchestrator
from scraper.result import ScrapeResult, BlockedError

class OkTier:
    def __init__(self, tier): self.tier = tier
    async def fetch(self, url):
        return ScrapeResult(url=url, markdown="# ok", tier=self.tier, status=200)

class BlockedTier:
    def __init__(self, tier): self.tier = tier
    async def fetch(self, url):
        raise BlockedError(f"tier{self.tier} blocked", status=403)

@pytest.mark.asyncio
async def test_stops_at_first_success():
    orch = Orchestrator([OkTier(1), BlockedTier(2)])
    r = await orch.scrape("https://x.com")
    assert r.tier == 1

@pytest.mark.asyncio
async def test_escalates_past_blocked_tier():
    orch = Orchestrator([BlockedTier(1), OkTier(2)])
    r = await orch.scrape("https://x.com")
    assert r.tier == 2

@pytest.mark.asyncio
async def test_raises_when_all_tiers_blocked():
    orch = Orchestrator([BlockedTier(1), BlockedTier(2)])
    with pytest.raises(BlockedError):
        await orch.scrape("https://x.com")

@pytest.mark.asyncio
async def test_records_attempts_in_meta():
    orch = Orchestrator([BlockedTier(1), OkTier(2)])
    r = await orch.scrape("https://x.com")
    assert r.meta["attempts"] == [1, 2]
