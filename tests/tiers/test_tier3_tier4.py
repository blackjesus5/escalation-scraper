import pytest
from pydantic import BaseModel

from scraper.tiers.tier3_agent import AgentTier
from scraper.tiers.tier4_api import ApiTier
from scraper.result import BlockedError


@pytest.mark.asyncio
async def test_tier3_returns_agent_markdown():
    tier = AgentTier(run_fn=lambda url, task, schema: "# Extracted by agent")
    r = await tier.fetch("https://x.com")
    assert r.tier == 3
    assert "agent" in r.markdown.lower()
    assert r.json is None


@pytest.mark.asyncio
async def test_tier3_empty_result_raises_blocked():
    tier = AgentTier(run_fn=lambda url, task, schema: "")
    with pytest.raises(BlockedError):
        await tier.fetch("https://x.com")


class _Product(BaseModel):
    name: str
    price: str


@pytest.mark.asyncio
async def test_tier3_structured_output_populates_json():
    tier = AgentTier(run_fn=lambda url, task, schema: _Product(name="Widget", price="$9.99"))
    r = await tier.fetch("https://x.com", schema=_Product)
    assert r.json == {"name": "Widget", "price": "$9.99"}
    # markdown mirrors the JSON so ScrapeResult.ok stays true for the ladder
    assert "Widget" in r.markdown


@pytest.mark.asyncio
async def test_tier3_schema_passed_to_run():
    seen = {}

    def fake(url, task, schema):
        seen["schema"] = schema
        return _Product(name="A", price="1")

    tier = AgentTier(run_fn=fake)
    await tier.fetch("https://x.com", schema=_Product)
    assert seen["schema"] is _Product


def test_tier3_run_kwargs_include_options_only_when_set():
    bare = AgentTier()
    kw = bare._run_kwargs(schema=None)
    assert "profile_id" not in kw and "proxy_country_code" not in kw and "cache_script" not in kw

    loaded = AgentTier(profile_id="p1", proxy_country="us",
                       workspace_id="w1", cache_script=True)
    kw = loaded._run_kwargs(schema=None)
    assert kw["profile_id"] == "p1"
    assert kw["proxy_country_code"] == "us"
    assert kw["cache_script"] is True
    assert kw["workspace_id"] == "w1"


def test_tier3_cache_script_needs_workspace():
    # cache_script requested but no workspace_id -> must NOT be sent (SDK would raise)
    tier = AgentTier(cache_script=True, workspace_id=None)
    kw = tier._run_kwargs(schema=None)
    assert "cache_script" not in kw
    assert "workspace_id" not in kw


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
async def test_agent_api_error_becomes_blocked_error_not_a_crash():
    BrowserUseError = pytest.importorskip("browser_use_sdk").BrowserUseError
    def boom(url, task, schema):
        raise BrowserUseError(402, "You need at least $0.10 in credits. Current balance: $0.00")
    with pytest.raises(BlockedError) as e:
        await AgentTier(run_fn=boom).fetch("https://x.com")
    assert e.value.status == 402 and "credits" in e.value.reason
