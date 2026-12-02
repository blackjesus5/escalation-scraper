from typing import Annotated

from pydantic import field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="SCRAPER_", env_file=".env")

    enable_http: bool = True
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

    # Tier 1 keeps one browser profile per site here, so Cloudflare cookies
    # survive between pages and runs. Empty string = fresh profile every fetch.
    profile_dir: str = "storage/profiles"

    # Browser tiers record the JSON a page loads (XHR/fetch) into meta.xhr.
    capture_xhr: bool = False

    # When every tier fails, try the Internet Archive's latest snapshot
    # (meta.source = "wayback"). Also --wayback on the command line.
    wayback: bool = False

    # TierMemory downgrade re-probe: fraction of visits that ignore the remembered
    # tier and retry from the cheapest, so a site that got easier is rediscovered.
    reprobe_rate: float = 0.05

    # Round-robin proxy pool for tier 1 (comma-separated). Empty = direct connection.
    # NoDecode: take the raw env string so our validator can split on commas
    # (otherwise pydantic-settings tries to JSON-parse it and fails).
    proxies: Annotated[list[str], NoDecode] = []

    # Per-site starting tier, e.g. SCRAPER_PINS="reddit.com=1,uxdesign.cc=1".
    # Matches the domain and its subdomains; overrides tier memory.
    pins: Annotated[dict[str, int], NoDecode] = {}

    # Bulk-crawl ops knobs (overridable per run via CLI flags).
    crawl_concurrency: int = 4        # how many URLs fetched at once
    crawl_rate_s: float = 1.0         # min seconds between requests to one domain
    respect_crawl_delay: bool = True  # honor robots.txt Crawl-delay when it's larger
    retry_attempts: int = 3           # tries per tier on transient network errors (1 = no retry)

    # 429 / Cloudflare 1015: wait and retry the same tier this many times before
    # escalating. Wait = Retry-After if sent, else rate_limit_wait_s * 2^(n-1).
    rate_limit_retries: int = 2
    rate_limit_wait_s: float = 5.0

    # Cap on paid-tier spend per run or crawl, in USD. Each tier 3 attempt counts
    # at its $0.50 hard cap, so 2.0 allows four agent runs.
    max_spend_usd: float = 2.0

    @field_validator("proxies", mode="before")
    @classmethod
    def _split_proxies(cls, v):
        # Accept a friendly comma-separated string from the env, not just JSON.
        if isinstance(v, str):
            return [p.strip() for p in v.split(",") if p.strip()]
        return v

    @field_validator("pins", mode="before")
    @classmethod
    def _split_pins(cls, v):
        if isinstance(v, str):
            out = {}
            for part in v.split(","):
                if "=" in part:
                    domain, tier = part.split("=", 1)
                    out[domain.strip().lower()] = int(tier)
            return out
        return v

    @property
    def agent_usable(self) -> bool:
        return self.enable_agent and bool(self.browser_use_api_key)

    @property
    def api_usable(self) -> bool:
        # A Firecrawl key is optional: enabling tier 4 without one falls back to
        # the keyless free tier (rate-limited). A key unlocks proxies and higher limits.
        return self.enable_api
