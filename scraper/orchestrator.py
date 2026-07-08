from scraper.result import ScrapeResult, BlockedError


class Orchestrator:
    """Runs a URL down an ordered list of tiers. Returns the first ScrapeResult
    that is ok; escalates on BlockedError or empty result. Raises BlockedError
    only if every tier fails."""

    def __init__(self, tiers):
        self.tiers = tiers

    async def scrape(self, url: str) -> ScrapeResult:
        attempts: list[int] = []
        last_error: BlockedError | None = None

        for tier in self.tiers:
            attempts.append(tier.tier)
            try:
                result = await tier.fetch(url)
            except BlockedError as e:
                last_error = e
                continue
            if result.ok:
                result.meta["attempts"] = attempts
                return result
            # empty but not raised (e.g. binary marker) -> escalate
            last_error = BlockedError(f"tier{tier.tier} empty", status=result.status)

        raise BlockedError(
            f"all tiers failed after {attempts}",
            status=last_error.status if last_error else 0,
        )


def build_orchestrator(settings) -> "Orchestrator":
    import os
    from scraper.tiers.tier1_stealth import StealthTier
    from scraper.tiers.tier2_browser import BrowserTier
    from scraper.tiers.tier3_agent import AgentTier
    from scraper.tiers.tier4_api import ApiTier

    tiers = []
    if settings.enable_stealth:
        tiers.append(StealthTier())
    if settings.enable_browser:
        tiers.append(BrowserTier())
    if settings.agent_usable:
        # browser-use reads this from the environment at run time.
        os.environ["BROWSER_USE_API_KEY"] = settings.browser_use_api_key
        tiers.append(AgentTier(api_key=settings.browser_use_api_key))
    if settings.api_usable:
        tiers.append(ApiTier(api_key=settings.firecrawl_api_key))
    return Orchestrator(tiers)
