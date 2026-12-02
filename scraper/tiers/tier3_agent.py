import json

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
    covers IP-reputation blocks the local tiers can't. Paid per run.

    Optional powers:
    - schema: pass a Pydantic model to fetch() to get validated structured
      JSON instead of Markdown (populates ScrapeResult.json).
    - profile_id: reuse a logged-in browser profile for login-gated sites.
    - proxy_country: force a residential proxy country (e.g. geo-locked pages).
    - cache_script + workspace_id: replay a cached script on repeat runs to
      cut cost; Browser Use requires a workspace_id when caching is on.
    """

    tier = 3
    cost_usd = MAX_COST_USD   # charged against SCRAPER_MAX_SPEND_USD per attempt

    def __init__(self, run_fn=None, api_key: str | None = None,
                 profile_id: str | None = None, proxy_country: str | None = None,
                 workspace_id: str | None = None, cache_script: bool = False):
        self._run_fn = run_fn
        # The SDK reads BROWSER_USE_API_KEY from the environment. build_orchestrator
        # sets it from settings before this tier runs; api_key is kept for reference.
        self._api_key = api_key
        self._profile_id = profile_id
        self._proxy_country = proxy_country
        self._workspace_id = workspace_id
        self._cache_script = cache_script

    def _run_kwargs(self, schema) -> dict:
        kwargs = {"model": AGENT_MODEL, "max_cost_usd": MAX_COST_USD}
        if schema is not None:
            kwargs["output_schema"] = schema
        if self._profile_id:
            kwargs["profile_id"] = self._profile_id
        if self._proxy_country:
            # proxy_country_code has a sentinel default in the SDK; only pass when set.
            kwargs["proxy_country_code"] = self._proxy_country
        if self._cache_script and self._workspace_id:
            kwargs["cache_script"] = True
            kwargs["workspace_id"] = self._workspace_id
        return kwargs

    async def _real_run(self, url: str, task: str, schema):
        from browser_use_sdk.v3 import AsyncBrowserUse

        client = AsyncBrowserUse()
        result = await client.run(f"{task}\nURL: {url}", **self._run_kwargs(schema))
        # With output_schema, result.output is a validated model instance; else a str.
        return result.output

    async def fetch(self, url: str, task: str = DEFAULT_TASK, schema=None) -> ScrapeResult:
        try:
            from browser_use_sdk import BrowserUseError
        except ImportError:          # optional "agent" extra not installed
            BrowserUseError = ()     # an empty tuple catches nothing
        try:
            if self._run_fn is not None:
                out = self._run_fn(url, task, schema)
            else:
                out = await self._real_run(url, task, schema)
        except BrowserUseError as e:
            # e.g. 402 out of credits: end the ladder with a trace, not a traceback.
            raise BlockedError(f"tier3 Browser Use API error: {e}", status=e.status_code) from e

        if schema is not None:
            data = out.model_dump() if hasattr(out, "model_dump") else out
            if not data:
                raise BlockedError("tier3 agent returned empty structured output", status=0)
            return ScrapeResult(
                url=url,
                markdown=json.dumps(data, indent=2, ensure_ascii=False),
                tier=self.tier, status=200, json=data,
            )

        md = str(out or "")
        if not md.strip():
            raise BlockedError("tier3 agent returned empty", status=0)
        return ScrapeResult(url=url, markdown=md, tier=self.tier, status=200)
