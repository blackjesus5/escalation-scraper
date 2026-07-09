import pytest
from scraper.tiers.tier3_agent import AgentTier
from scraper.tiers.tier4_api import ApiTier

@pytest.mark.asyncio
async def test_tier3_returns_agent_markdown():
    tier = AgentTier(run_fn=lambda url, task: "# Extracted by agent")
    r = await tier.fetch("https://x.com")
    assert r.tier == 3
    assert "agent" in r.markdown.lower()

@pytest.mark.asyncio
async def test_tier4_returns_api_markdown():
    tier = ApiTier(scrape_fn=lambda url: {"markdown": "# From Firecrawl", "statusCode": 200})
    r = await tier.fetch("https://x.com")
    assert r.tier == 4
    assert "firecrawl" in r.markdown.lower()

@pytest.mark.asyncio
async def test_tier4_reads_status_from_metadata():
    tier = ApiTier(scrape_fn=lambda url: {"markdown": "# ok", "metadata": {"statusCode": 201}})
    r = await tier.fetch("https://x.com")
    assert r.status == 201

@pytest.mark.asyncio
async def test_tier3_empty_result_raises_blocked():
    from scraper.result import BlockedError
    tier = AgentTier(run_fn=lambda url, task: "")
    with pytest.raises(BlockedError):
        await tier.fetch("https://x.com")
