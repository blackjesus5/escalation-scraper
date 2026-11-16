from scraper.result import ScrapeResult, BlockedError
from scraper.ops.retry import with_retry


class Orchestrator:
    """Runs a URL down an ordered list of tiers. Returns the first ScrapeResult
    that is ok; escalates on BlockedError or empty result. Raises BlockedError
    only if every tier fails. If a TierMemory is supplied, starts each URL at the
    tier that last succeeded for its domain and records the new winner.

    Each tier's fetch is retried on transient network errors (timeouts, dropped
    connections) with exponential backoff before the tier is considered failed."""

    def __init__(self, tiers, memory=None, retry_attempts=1, sleep=None):
        self.tiers = tiers
        self.memory = memory
        self._retry_attempts = retry_attempts
        self._sleep = sleep

    def _ordered(self, url: str):
        if not self.memory:
            return self.tiers
        if self.memory.should_reprobe():
            return self.tiers            # forced cheap-first re-probe -> downgrades memory
        remembered = self.memory.get(url)
        if remembered is None:
            return self.tiers
        preferred = [t for t in self.tiers if t.tier == remembered]
        rest = [t for t in self.tiers if t.tier != remembered]
        return preferred + rest

    async def scrape(self, url: str) -> ScrapeResult:
        attempts: list[int] = []
        last_error: BlockedError | None = None

        for tier in self._ordered(url):
            attempts.append(tier.tier)
            try:
                result = await with_retry(
                    lambda t=tier: t.fetch(url),
                    attempts=self._retry_attempts,
                    sleep=self._sleep,
                )
            except BlockedError as e:
                last_error = e
                continue
            if result.ok:
                result.meta["attempts"] = attempts
                if self.memory:
                    self.memory.record(url, result.tier)
                return result
            last_error = BlockedError(f"tier{tier.tier} empty", status=result.status)

        raise BlockedError(
            f"all tiers failed after {attempts}",
            status=last_error.status if last_error else 0,
        )


def build_orchestrator(settings) -> "Orchestrator":
    import os
    from scraper.tiers.tier0_http import HttpTier
    from scraper.tiers.tier1_stealth import StealthTier
    from scraper.tiers.tier2_browser import BrowserTier
    from scraper.tiers.tier3_agent import AgentTier
    from scraper.tiers.tier4_api import ApiTier
    from scraper.ops.proxies import ProxyPool

    tiers = []
    pool = ProxyPool(settings.proxies) if settings.proxies else None
    if settings.enable_http:
        tiers.append(HttpTier(proxy_pool=pool))
    if settings.enable_stealth:
        tiers.append(StealthTier(proxy_pool=pool))
    if settings.enable_browser:
        tiers.append(BrowserTier())
    if settings.agent_usable:
        # browser-use reads this from the environment at run time.
        os.environ["BROWSER_USE_API_KEY"] = settings.browser_use_api_key
        tiers.append(AgentTier(
            api_key=settings.browser_use_api_key,
            profile_id=settings.agent_profile_id,
            proxy_country=settings.agent_proxy_country,
            workspace_id=settings.agent_workspace_id,
            cache_script=settings.agent_cache_script,
        ))
    if settings.api_usable:
        tiers.append(ApiTier(api_key=settings.firecrawl_api_key))
    from scraper.memory import TierMemory
    memory = TierMemory(path=".scraper_memory.json", reprobe_rate=settings.reprobe_rate)
    return Orchestrator(tiers, memory=memory, retry_attempts=settings.retry_attempts)
