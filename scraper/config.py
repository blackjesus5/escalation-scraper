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

    tier_timeout_s: int = 30

    @property
    def agent_usable(self) -> bool:
        return self.enable_agent and bool(self.browser_use_api_key)

    @property
    def api_usable(self) -> bool:
        return self.enable_api and bool(self.firecrawl_api_key)
