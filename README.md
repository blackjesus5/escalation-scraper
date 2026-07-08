# Escalation-Ladder Scraper

One scraper, four tiers. Tries the cheapest fetch first, escalates only when blocked.

## Install

    pip install -e ".[browser,dev]"        # free tiers (1 + 2)
    playwright install chromium            # required for tier 2
    pip install -e ".[browser,agent,api]"  # add paid tiers (3 + 4)

## Configure (optional, for tiers 3–4)

Create `.env`:

    SCRAPER_ENABLE_AGENT=true
    SCRAPER_BROWSER_USE_API_KEY=bu-...
    SCRAPER_ENABLE_API=true
    SCRAPER_FIRECRAWL_API_KEY=fc-...

## Use

    python -m scraper https://example.com
    python -m scraper https://example.com --format json

## Tiers

1. Scrapling stealth HTTP — cheapest, browser TLS/HTTP2 fingerprint
2. Crawlee + Playwright — real browser, runs JS
3. browser-use agent — logins / multi-step (needs BROWSER_USE_API_KEY, token cost)
4. Firecrawl API — managed proxies for hardest sites (paid)
