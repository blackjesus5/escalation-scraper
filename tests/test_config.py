from scraper.config import Settings

def test_defaults_enable_only_free_tiers():
    s = Settings(_env_file=None)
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
