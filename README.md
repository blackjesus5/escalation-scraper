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

Ops / crawl options, all optional:

    SCRAPER_REPROBE_RATE=0.05                  # fraction of visits that retry the cheap tier (memory downgrade)
    SCRAPER_PROXIES=http://p1:8080,http://p2   # round-robin proxy pool for tier 1 (comma-separated)

## Use

    python -m scraper https://example.com
    python -m scraper https://example.com --format json
    python -m scraper https://shop.com/item --extract "name,price,rating"   # typed JSON (paid agent)
    python -m scraper https://shop.com/item --css "name=.title,price=.price" # typed JSON (free selectors)
    python -m scraper --crawl urls.txt                                       # bulk crawl -> JSONL
    cat urls.txt | python -m scraper --crawl -                               # URLs from stdin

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
- **CLI `--css "name=.sel,title=#id"`** — free. Runs the ladder, then pulls fields with
  Scrapling's adaptive CSS selectors (self-heal across redesigns). Works on HTML tiers
  (1–2); if the page only resolved via tier 3/4 there's no HTML, so use `--extract`.
- **`scraper.parse.extract_fields(html, {...})`** — the same selector engine as a library
  function, when you're calling from Python.

## Bulk crawl

    python -m scraper --crawl urls.txt          # one URL per line (# comments ok), JSONL out

The crawler drives the full ladder per URL and adds the ops concerns: honors each
domain's `robots.txt`, dedups repeat URLs, rate-limits per domain (default 1s), and runs
up to 4 concurrently. A URL that all tiers fail is skipped, not fatal. Output is one JSON
object per line (`url`, `tier`, `status`, `markdown`).

## Known limitations

- **Proxy rotation logic is tested; the live proxy path is not.** `ProxyPool` round-robin
  and its wiring into tier 1 are covered by unit tests, but the actual Scrapling `proxy=`
  request path hasn't been exercised against real proxies (none available to test with).
- **`--css` needs HTML.** It works on tiers 1–2 (which carry source HTML). If a page only
  succeeds at tier 3/4 there's no HTML to select against — use `--extract` instead.
- **Hardest sites still need paid help.** IP-reputation blocks (DataDome, Cloudflare
  Turnstile) require residential proxies. Tier 3 (Browser Use Cloud) covers most via
  its residential proxies + CAPTCHA solving; tier 4 (Firecrawl) is the last fallback.
  Both are off by default.

Done in v2 (previously listed here): TierMemory now downgrades via `SCRAPER_REPROBE_RATE`;
`--css` gives free CLI selector extraction; `--crawl` adds the bulk ops layer (queue,
dedup, robots.txt, per-domain rate limiting, proxy pool).
