import pytest


@pytest.fixture(autouse=True)
def isolate_scraper_env(monkeypatch):
    """Third-party imports (scrapling, browser-use SDK) call load_dotenv() and
    push the project .env into os.environ, which would leak the user's real
    tier settings into tests. Strip SCRAPER_* so tests see true defaults."""
    import os
    for key in [k for k in os.environ if k.startswith("SCRAPER_")]:
        monkeypatch.delenv(key)
