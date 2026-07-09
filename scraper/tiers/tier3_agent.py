from scraper.result import ScrapeResult, BlockedError

DEFAULT_TASK = "Open the page, dismiss cookie/login walls if trivial, and return the main content as Markdown."

# Hard spend ceiling per cloud run; tier 3 must never silently burn credits.
MAX_COST_USD = 0.50
# Pin the model: the server's default can be a newer id than the installed SDK's
# validation enum accepts, which crashes on session create. bu-mini is Browser
# Use's cheapest optimized model — keeps runs fast and within the cost cap.
AGENT_MODEL = "bu-mini"


class AgentTier:
    """Tier 3: Browser Use Cloud agent. Runs in their infrastructure with
    stealth browsers, residential proxies, and CAPTCHA solving — so it also
    covers IP-reputation blocks the local tiers can't. Paid per run."""

    tier = 3

    def __init__(self, run_fn=None, api_key: str | None = None):
        self._run_fn = run_fn
        # The SDK reads BROWSER_USE_API_KEY from the environment. build_orchestrator
        # sets it from settings before this tier runs; api_key is kept for reference.
        self._api_key = api_key

    async def _real_run(self, url: str, task: str) -> str:
        from browser_use_sdk.v3 import AsyncBrowserUse

        client = AsyncBrowserUse()
        result = await client.run(f"{task}\nURL: {url}", model=AGENT_MODEL,
                                  max_cost_usd=MAX_COST_USD)
        return str(result.output or "")

    async def fetch(self, url: str, task: str = DEFAULT_TASK) -> ScrapeResult:
        if self._run_fn is not None:
            md = self._run_fn(url, task)
        else:
            md = await self._real_run(url, task)
        if not md.strip():
            raise BlockedError("tier3 agent returned empty", status=0)
        return ScrapeResult(url=url, markdown=md, tier=self.tier, status=200)
