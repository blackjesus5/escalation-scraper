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
