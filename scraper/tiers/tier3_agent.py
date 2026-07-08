from scraper.result import ScrapeResult

DEFAULT_TASK = "Open the page, dismiss cookie/login walls if trivial, and return the main content as Markdown."


class AgentTier:
    """Tier 3: browser-use LLM agent drives a real browser. Handles logins,
    multi-step flows, and UIs no static selector survives. Token-expensive —
    last self-hosted resort."""

    tier = 3

    def __init__(self, run_fn=None, api_key: str | None = None):
        self._run_fn = run_fn
        # browser-use reads BROWSER_USE_API_KEY from the environment. build_orchestrator
        # sets it from settings before this tier runs; api_key is kept for reference.
        self._api_key = api_key

    async def _real_run(self, url: str, task: str) -> str:
        # browser-use ships its own ChatBrowserUse — no langchain dependency.
        from browser_use import Agent, ChatBrowserUse

        agent = Agent(task=f"{task}\nURL: {url}",
                      llm=ChatBrowserUse(model="bu-2-0"))
        history = await agent.run()
        return str(history.final_result() or "")

    async def fetch(self, url: str, task: str = DEFAULT_TASK) -> ScrapeResult:
        if self._run_fn is not None:
            md = self._run_fn(url, task)
        else:
            md = await self._real_run(url, task)
        return ScrapeResult(url=url, markdown=md, tier=self.tier, status=200)
