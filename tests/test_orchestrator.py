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


from scraper.orchestrator import build_orchestrator
from scraper.config import Settings

def test_build_includes_only_enabled_tiers():
    s = Settings(_env_file=None, enable_agent=False, enable_api=False)
    orch = build_orchestrator(s)
    tiers = [t.tier for t in orch.tiers]
    assert tiers == [0, 1, 2]

def test_build_adds_agent_and_api_when_usable():
    s = Settings(_env_file=None, enable_agent=True, browser_use_api_key="bu-x",
                 enable_api=True, firecrawl_api_key="fc-x")
    orch = build_orchestrator(s)
    tiers = [t.tier for t in orch.tiers]
    assert tiers == [0, 1, 2, 3, 4]

def test_build_adds_keyless_api_tier_without_key():
    s = Settings(_env_file=None, enable_api=True, firecrawl_api_key=None)
    orch = build_orchestrator(s)
    tiers = [t.tier for t in orch.tiers]
    assert tiers == [0, 1, 2, 4]   # tier 4 present on keyless free tier


from scraper.memory import TierMemory

class RecordingTier:
    """Fake tier that records whether it was called."""
    def __init__(self, tier, ok=True):
        self.tier = tier
        self.ok = ok
        self.called = False
    async def fetch(self, url):
        self.called = True
        if self.ok:
            return ScrapeResult(url=url, markdown="# ok", tier=self.tier, status=200)
        raise BlockedError(f"tier{self.tier} blocked", status=403)

@pytest.mark.asyncio
async def test_memory_starts_at_remembered_tier():
    mem = TierMemory()
    mem.record("https://a.com/x", 2)
    t1, t2 = RecordingTier(1), RecordingTier(2)
    orch = Orchestrator([t1, t2], memory=mem)
    r = await orch.scrape("https://a.com/y")
    assert r.tier == 2
    assert t1.called is False       # tier 1 skipped, memory sent us to tier 2

@pytest.mark.asyncio
async def test_memory_records_winning_tier():
    mem = TierMemory()
    orch = Orchestrator([RecordingTier(1, ok=False), RecordingTier(2, ok=True)], memory=mem)
    await orch.scrape("https://b.com/x")
    assert mem.get("https://b.com/anything") == 2


@pytest.mark.asyncio
async def test_reprobe_ignores_memory_and_starts_cheap():
    mem = TierMemory(reprobe_rate=1.0, rng=lambda: 0.0)  # always reprobe
    mem.record("https://a.com/x", 2)
    t1, t2 = RecordingTier(1), RecordingTier(2)
    orch = Orchestrator([t1, t2], memory=mem)
    r = await orch.scrape("https://a.com/y")
    assert r.tier == 1
    assert t1.called is True

@pytest.mark.asyncio
async def test_no_reprobe_uses_memory():
    mem = TierMemory(reprobe_rate=0.0)
    mem.record("https://a.com/x", 2)
    t1, t2 = RecordingTier(1), RecordingTier(2)
    orch = Orchestrator([t1, t2], memory=mem)
    r = await orch.scrape("https://a.com/y")
    assert r.tier == 2
    assert t1.called is False


class FlakyThenOkTier:
    """Raises a transient network error N times, then succeeds."""
    def __init__(self, tier, fails):
        self.tier = tier
        self._fails = fails
        self.calls = 0
    async def fetch(self, url):
        self.calls += 1
        if self.calls <= self._fails:
            raise ConnectionError("transient")
        return ScrapeResult(url=url, markdown="# ok", tier=self.tier, status=200)

@pytest.mark.asyncio
async def test_retries_transient_error_on_same_tier():
    tier = FlakyThenOkTier(1, fails=2)
    async def noop_sleep(s):
        pass
    orch = Orchestrator([tier], retry_attempts=3, sleep=noop_sleep)
    r = await orch.scrape("https://x.com")
    assert r.tier == 1
    assert tier.calls == 3  # two failures retried, third succeeded — never escalated


from scraper.gate import Verdict


class ScriptedTier:
    """Fake tier: raises the scripted BlockedErrors in order, then succeeds."""
    def __init__(self, tier, errors=()):
        self.tier = tier
        self._errors = list(errors)
        self.calls = 0

    async def fetch(self, url):
        self.calls += 1
        if self._errors:
            raise self._errors.pop(0)
        return ScrapeResult(url=url, markdown="# ok", tier=self.tier, status=200)


def rl(retry_after=None):
    return BlockedError("rate limited", status=429, verdict=Verdict.RATE_LIMITED, retry_after=retry_after)


def recorder():
    sleeps = []

    async def sleep(seconds):
        sleeps.append(seconds)
    return sleeps, sleep


@pytest.mark.asyncio
async def test_rate_limit_waits_and_retries_same_tier():
    sleeps, sleep = recorder()
    t0, t1 = ScriptedTier(0, [rl(retry_after=7.0)]), ScriptedTier(1)
    r = await Orchestrator([t0, t1], sleep=sleep, rate_limit_retries=2).scrape("https://x.com")
    assert r.tier == 0
    assert t1.calls == 0
    assert sleeps == [7.0]


@pytest.mark.asyncio
async def test_rate_limit_without_retry_after_backs_off():
    sleeps, sleep = recorder()
    t0 = ScriptedTier(0, [rl(), rl()])
    r = await Orchestrator([t0], sleep=sleep, rate_limit_retries=2, rate_limit_wait_s=5.0).scrape("https://x.com")
    assert r.tier == 0
    assert sleeps == [5.0, 10.0]


@pytest.mark.asyncio
async def test_rate_limit_escalates_after_retries_run_out():
    sleeps, sleep = recorder()
    t0, t1 = ScriptedTier(0, [rl(), rl(), rl()]), ScriptedTier(1)
    r = await Orchestrator([t0, t1], sleep=sleep, rate_limit_retries=2, rate_limit_wait_s=1.0).scrape("https://x.com")
    assert r.tier == 1
    assert len(sleeps) == 2


@pytest.mark.asyncio
async def test_ip_block_skips_free_tiers_to_paid():
    ban = BlockedError("banned", status=403, verdict=Verdict.BLOCKED_IP)
    t0, t1, t2, t3 = ScriptedTier(0, [ban]), ScriptedTier(1), ScriptedTier(2), ScriptedTier(3)
    r = await Orchestrator([t0, t1, t2, t3]).scrape("https://x.com")
    assert r.tier == 3
    assert t1.calls == 0 and t2.calls == 0


@pytest.mark.asyncio
async def test_ip_block_without_paid_tier_gives_up():
    ban = BlockedError("banned", status=403, verdict=Verdict.BLOCKED_IP)
    t0, t1 = ScriptedTier(0, [ban]), ScriptedTier(1)
    with pytest.raises(BlockedError) as e:
        await Orchestrator([t0, t1]).scrape("https://x.com")
    assert t1.calls == 0
    assert e.value.verdict is Verdict.BLOCKED_IP


@pytest.mark.asyncio
async def test_trace_recorded_on_success():
    ch = BlockedError("challenge", status=403, verdict=Verdict.CHALLENGE)
    r = await Orchestrator([ScriptedTier(0, [ch]), ScriptedTier(1)]).scrape("https://x.com")
    assert [s["verdict"] for s in r.meta["trace"]] == ["challenge", "ok"]
    assert [s["tier"] for s in r.meta["trace"]] == [0, 1]
    assert all("seconds" in s and "reason" in s for s in r.meta["trace"])


@pytest.mark.asyncio
async def test_trace_attached_to_final_error():
    ch = BlockedError("challenge", status=403, verdict=Verdict.CHALLENGE)
    plain = BlockedError("no", status=403)
    with pytest.raises(BlockedError) as e:
        await Orchestrator([ScriptedTier(0, [ch]), ScriptedTier(1, [plain])]).scrape("https://x.com")
    assert [s["verdict"] for s in e.value.trace] == ["challenge", "blocked"]


def test_build_passes_rate_limit_settings():
    s = Settings(_env_file=None, rate_limit_retries=4, rate_limit_wait_s=1.5)
    orch = build_orchestrator(s)
    assert orch._rate_limit_retries == 4
    assert orch._rate_limit_wait_s == 1.5


@pytest.mark.asyncio
async def test_pin_skips_cheaper_tiers_including_subdomains():
    t0, t1 = ScriptedTier(0), ScriptedTier(1)
    orch = Orchestrator([t0, t1], pins={"reddit.com": 1})
    r = await orch.scrape("https://www.reddit.com/r/x")
    assert r.tier == 1
    assert t0.calls == 0


@pytest.mark.asyncio
async def test_pin_does_not_match_other_domains():
    t0, t1 = ScriptedTier(0), ScriptedTier(1)
    r = await Orchestrator([t0, t1], pins={"reddit.com": 1}).scrape("https://notreddit.com/")
    assert r.tier == 0


@pytest.mark.asyncio
async def test_pin_overrides_memory():
    mem = TierMemory()
    mem.record("https://www.reddit.com/a", 0)
    t0, t1 = ScriptedTier(0), ScriptedTier(1)
    r = await Orchestrator([t0, t1], memory=mem, pins={"reddit.com": 1}).scrape("https://www.reddit.com/b")
    assert r.tier == 1


def test_build_passes_pins():
    s = Settings(_env_file=None, pins={"reddit.com": 1})
    assert build_orchestrator(s)._pins == {"reddit.com": 1}
