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
    SCRAPER_FIRECRAWL_API_KEY=fc-...            # optional — omit for keyless free tier

Tier 3 (Browser Use Cloud) extras, all optional:

    SCRAPER_AGENT_PROFILE_ID=...               # reuse a logged-in profile for gated sites
    SCRAPER_AGENT_PROXY_COUNTRY=us             # force residential proxy country
    SCRAPER_AGENT_WORKSPACE_ID=...             # required if caching scripts
    SCRAPER_AGENT_CACHE_SCRIPT=true            # replay cached script on repeat runs (cost saver)

## Use

    python -m scraper https://example.com
    python -m scraper https://example.com --format json
    python -m scraper https://shop.com/item --extract "name,price,rating"   # typed JSON

## Tiers

1. Scrapling stealth HTTP — cheapest, browser TLS/HTTP2 fingerprint
2. Crawlee + Playwright — real browser, runs JS
3. Browser Use Cloud agent — logins, CAPTCHAs, residential proxies, structured
   extraction (needs BROWSER_USE_API_KEY, paid per run, capped at $0.50/run)
4. Firecrawl API — managed proxies for hardest sites. With a key: SDK (proxies,
   higher limits). Without a key: keyless free tier over REST (rate-limited).

## Documents

Binary documents (PDF, DOCX, XLSX, PPTX) are detected at tier 1 and converted to
Markdown via markitdown — a URL ending in `.pdf` returns its text, not an error.
PDF support ships in the `markitdown[pdf]` dependency (installed automatically).

## Structured extraction

Two ways to get structured data:

- **CLI `--extract "name,price,..."`** — the agent tier (tier 3) reads the page and
  fills the named fields from natural language, no CSS selectors needed. Returns typed
  JSON. Uses the paid agent tier; requires `SCRAPER_ENABLE_AGENT` + key.
- **`scraper.parse.extract_fields(html, {"price": ".price", ...})`** — a free library
  function using Scrapling's adaptive CSS selectors (self-heal across redesigns). Call
  it on a result's source HTML when you know the selectors and want to avoid paid calls.

## Known limitations (v1)

- **TierMemory only escalates.** Once a domain is recorded at, say, tier 2, it always
  starts there — it never re-probes whether cheaper tier 1 would now succeed. A domain
  that got harder self-corrects upward; one that got easier stays over-tiered. A periodic
  cheap-tier re-probe is a planned v2 refinement.
- **No proxy pool / robots.txt / rate limiting yet.** Single-URL fetch only; the bulk
  ops layer (queue, dedup, proxies, robots policy) is scoped for v2 in the plan.
- **Hardest sites still need paid help.** IP-reputation blocks (DataDome, Cloudflare
  Turnstile) require residential proxies. Tier 3 (Browser Use Cloud) covers most via
  its residential proxies + CAPTCHA solving; tier 4 (Firecrawl) is the last fallback.
  Both are off by default.
