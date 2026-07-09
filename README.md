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
3. Browser Use Cloud agent — logins, CAPTCHAs, residential proxies (needs BROWSER_USE_API_KEY, paid per run, capped at $0.50/run)
4. Firecrawl API — managed proxies for hardest sites (paid)

## Documents

Binary documents (PDF, DOCX, XLSX, PPTX) are detected at tier 1 and converted to
Markdown via markitdown — a URL ending in `.pdf` returns its text, not an error.
PDF support ships in the `markitdown[pdf]` dependency (installed automatically).

## Structured extraction

`scraper.parse.extract_fields(html, {"price": ".price", ...})` pulls named fields
with Scrapling's adaptive selectors (they self-heal across site redesigns). It's a
library function — call it on a result's source HTML. It is **not** wired into the
default CLI flow, so `--format json` leaves `"json": null` unless you extract yourself.

## Known limitations (v1)

- **TierMemory only escalates.** Once a domain is recorded at, say, tier 2, it always
  starts there — it never re-probes whether cheaper tier 1 would now succeed. A domain
  that got harder self-corrects upward; one that got easier stays over-tiered. A periodic
  cheap-tier re-probe is a planned v2 refinement.
- **No proxy pool / robots.txt / rate limiting yet.** Single-URL fetch only; the bulk
  ops layer (queue, dedup, proxies, robots policy) is scoped for v2 in the plan.
- **Hardest sites still need paid help.** IP-reputation blocks (DataDome, Cloudflare
  Turnstile) require residential proxies or tier 4 (Firecrawl), which is off by default.
