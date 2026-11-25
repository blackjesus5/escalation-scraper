from scraper.config import Settings

def test_defaults_enable_only_free_tiers():
    s = Settings(_env_file=None)
    assert s.enable_http is True
    assert s.enable_stealth is True
    assert s.enable_browser is True
    assert s.enable_agent is False   # off: needs LLM key + tokens
    assert s.enable_api is False     # off: needs paid Firecrawl key

def test_agent_auto_disabled_without_key():
    s = Settings(_env_file=None, enable_agent=True, browser_use_api_key=None)
    assert s.agent_usable is False

def test_agent_usable_with_key():
    s = Settings(_env_file=None, enable_agent=True, browser_use_api_key="bu-x")
    assert s.agent_usable is True

def test_api_usable_without_key_uses_keyless_free_tier():
    s = Settings(_env_file=None, enable_api=True, firecrawl_api_key=None)
    assert s.api_usable is True   # keyless free tier, no key required

def test_api_disabled_when_not_enabled():
    s = Settings(_env_file=None, enable_api=False, firecrawl_api_key="fc-x")
    assert s.api_usable is False


def test_proxies_parse_comma_separated(monkeypatch):
    monkeypatch.setenv("SCRAPER_PROXIES", "http://a:1, http://b:2")
    from scraper.config import Settings
    s = Settings(_env_file=None)
    assert s.proxies == ["http://a:1", "http://b:2"]


def test_rate_limit_defaults():
    s = Settings(_env_file=None)
    assert s.rate_limit_retries == 2
    assert s.rate_limit_wait_s == 5.0


def test_pins_parse_from_env(monkeypatch):
    monkeypatch.setenv("SCRAPER_PINS", "Reddit.com=1, uxdesign.cc=2")
    s = Settings(_env_file=None)
    assert s.pins == {"reddit.com": 1, "uxdesign.cc": 2}


def test_pins_default_empty():
    assert Settings(_env_file=None).pins == {}


def test_max_spend_default(monkeypatch):
    assert Settings(_env_file=None).max_spend_usd == 2.0
    monkeypatch.setenv("SCRAPER_MAX_SPEND_USD", "0.75")
    assert Settings(_env_file=None).max_spend_usd == 0.75
