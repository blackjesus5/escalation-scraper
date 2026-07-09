from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="SCRAPER_", env_file=".env")

    enable_stealth: bool = True
    enable_browser: bool = True
    enable_agent: bool = False
    enable_api: bool = False

    # browser-use (tier 3) authenticates via BROWSER_USE_API_KEY, not an OpenAI key.
    browser_use_api_key: str | None = None
    firecrawl_api_key: str | None = None

    # Tier 3 (Browser Use Cloud) options — all optional, default off/unset.
    agent_profile_id: str | None = None    # reuse a logged-in browser profile (login-gated sites)
    agent_proxy_country: str | None = None  # residential proxy country code, e.g. "us"
    agent_workspace_id: str | None = None  # required by Browser Use when script caching is on
    agent_cache_script: bool = False       # replay a cached script on repeat runs (needs workspace_id)

    tier_timeout_s: int = 30

    # TierMemory downgrade re-probe: fraction of visits that ignore the remembered
    # tier and retry from the cheapest, so a site that got easier is rediscovered.
    reprobe_rate: float = 0.05

    # Round-robin proxy pool for tier 1 (comma-separated). Empty = direct connection.
    proxies: list[str] = []

    @property
    def agent_usable(self) -> bool:
        return self.enable_agent and bool(self.browser_use_api_key)

    @property
    def api_usable(self) -> bool:
        # A Firecrawl key is optional: enabling tier 4 without one falls back to
        # the keyless free tier (rate-limited). A key unlocks proxies and higher limits.
        return self.enable_api
