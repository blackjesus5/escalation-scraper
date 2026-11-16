## Analysis: the local Scraper compared with the methods above

> **Snapshot:** written on 2026-11-16 *before* fixes 1–3 (detector, `solve_cloudflare`, tier 0) were built and merged. What changed afterwards is in [`docs/1-getting-started/overview.md`](../1-getting-started/overview.md).

- **Subject:** `this repository` (escalation-scraper v0.1.0, about 570 lines of Python, all 88 tests passing)
- **Analysed:** 2026-11-16

### How it works today

```
URL
 │
 ├─ crawl mode only: robots.txt check → dedup → per-domain rate limit (1s, honors Crawl-delay)
 │
 ▼
Orchestrator  (tier order from TierMemory: domain → last winning tier; 5% re-probe cheap-first)
 │
 ├─ Tier 1  Scrapling StealthyFetcher ── stealth Chromium (headless), optional round-robin proxy
 │            └─ is_blocked()? → escalate
 ├─ Tier 2  Crawlee PlaywrightCrawler ── regular Playwright Chromium
 │            └─ is_blocked()? → escalate
 ├─ Tier 3  Browser Use Cloud agent ──── paid, residential proxies + CAPTCHA solving, $0.50/run cap
 │            └─ empty? → escalate
 └─ Tier 4  Firecrawl API ────────────── key or keyless free tier
              └─ empty? → "All tiers failed"
 │
 ▼
markitdown → Markdown (PDF/DOCX handled at tier 1), optional --css fields via Scrapling selectors
```

- **Retries vs escalation:** transient network errors are retried in the same tier (3 attempts, exponential backoff). A block (`BlockedError`) moves the URL to the next tier.
- **When a page counts as blocked** (`scraper/detect.py`), any one of these:
  - status 401, 403, 407, 429 or 503
  - HTML containing "just a moment", "checking your browser", "cf-challenge", "captcha" or "access denied"
  - fewer than 200 characters of text

### Finding 1: the block detector rejects good pages, at a cost

- **What happened:** tier 1 was re-run on Medium and Reddit. Both returned 200 with real content (234 KB and 935 KB).
- **Why they were rejected anyway:** the bare "captcha" marker matched ordinary reCAPTCHA code on the page:
  - Medium: `.grecaptcha-badge{visibility:hidden}` in its CSS
  - Reddit: a `gstatic.com/recaptcha/...` script tag
- **Likely cost:** `.scraper_memory.json` records these domains as tier-3-only (paid). They are probably the same false positive, so paid runs happened for pages tier 1 had already fetched:
  - `www.reddit.com`
  - `uxdesign.cc` (hosted on Medium)
  - `designerup.co`
  - `www.awwwards.com`
  - `www.sac-cas.ch`
- **Same risk elsewhere:**
  - The "access denied" marker can match ordinary page text the same way.
  - The 200-character length check doesn't strip tags (it only removes `<` and `>`), so it almost never fires.

### Finding 2: tier 1 isn't the cheap HTTP tier its docstring describes

- In Scrapling 0.4.10, `StealthyFetcher` is a stealth **Chromium browser**. Every URL launches a browser.
- The docstring describes something else: "browser-grade TLS/HTTP2 fingerprint, no real browser process". That is Scrapling's **`Fetcher`**, curl_cffi with `impersonate`. It's installed but never used.
- **Consequence 1:** there's no plain-HTTP fast path, which every article starts with.
- **Consequence 2:** tier 2 (plain Crawlee Playwright) is probably less stealthy than tier 1. The ladder steps down in stealth before it steps up in cost.

### Comparison with the methods from the summaries

| Method (source) | Scraper today | Gap |
|---|---|---|
| Browser-matching TLS/HTTP2 over plain HTTP: curl_cffi, utls (#5, #7, #10) | Missing (tier 1 is a browser) | Scrapling `Fetcher(impersonate="chrome")` is installed but unused |
| Escalate from cheap to heavy: HTTP, browser, solver, API (#3, #7, #9, #10) | Yes: 4 tiers plus per-domain memory and re-probe, ahead of most articles | Rung order: tier 2 is weaker than tier 1 |
| Detect challenges in the body, don't trust a 200 (#6, #9, #10) | Yes, but crude | False positives (above). Misses the `cf-mitigated: challenge` header, `cf_chl_opt` and `/cdn-cgi/challenge-platform/` |
| Stealth browser: Camoufox, SeleniumBase UC, patched Chromium (#5, #2) | Yes, tier 1 | Fine. `hide_canvas` and `block_webrtc` are available but off |
| Wait out or solve the JS challenge and Turnstile (#5, #9) | Not enabled | Scrapling's built-in `solve_cloudflare=True` (Turnstile and interstitial) is one argument away |
| Reuse `cf_clearance` with the same IP and User-Agent (#5, #10) | No: a fresh temporary profile per fetch | Persist `user_data_dir` per domain, or carry cookies into the HTTP tier |
| Consistent fingerprint: User-Agent, TLS, locale and proxy country (#5, #6, #10) | Partly: Scrapling generates a matching User-Agent | No `locale` or `timezone_id` matched to the proxy's location |
| Residential proxies with sticky sessions (#3, #5, #9) | Round-robin pool on tier 1 only. Tier 3 has residential proxies. | No stickiness, so the IP can change in the middle of a challenge |
| CAPTCHA solver service (#5, #10) | Tier 3 (paid) | Fine as a paid fallback |
| Managed API as last resort (#2, #6) | Tier 4 Firecrawl, including keyless | Matches the n8n thread's advice |
| Embedded JSON and XHR capture, e.g. `__NEXT_DATA__`, JSON-LD (#7) | Missing | A cheap win on single-page-app sites |
| Hidden feeds and sitemaps before scraping (#2) | Missing | Optional |
| Wayback Machine archive fallback (#6) | Missing | Optional free tier |
| AI Labyrinth / fake-content validation (#5) | Missing | Low priority |
| Robots, rate limit, crawl-delay, backoff, resume (#2 hardening) | Yes, in `--crawl` mode | Single-URL mode skips robots.txt |
| Calling the origin IP, reverse-engineering the JS challenge (#5) | Absent | Correctly left out: fragile and legally grey |
| Honest bot identification (#8 Cloudflare Browser Run) | Robots checks use the User-Agent `escalation-scraper`; page fetches present as a browser | A policy choice |

### Recommended changes, highest value first

1. **Fix `detect.py`.**
   - Drop the bare "captcha" and "access denied" markers.
   - Use Cloudflare-specific signals instead:
     - the `cf-mitigated` header
     - `cf_chl_opt`
     - `/cdn-cgi/challenge-platform/`
     - `<title>Just a moment`
     - `challenges.cloudflare.com/turnstile`, but only on pages with little text
   - Make the length check strip tags properly.
   - Add a test for each false positive.
   - Then clear the stale tier-3 entries from `.scraper_memory.json`.
2. **Enable `solve_cloudflare=True` in tier 1.**
3. **Add a real HTTP tier 0** using Scrapling `AsyncFetcher(impersonate="chrome")`. It needs no new dependency.
4. **Rethink tier 2.** Either drop it, or make it genuinely different from tier 1: for example `StealthyFetcher` with `real_chrome=True`, or a visible (headful) browser window.
5. **Later:**
   - a persistent profile per domain, so `cf_clearance` is reused
   - sticky proxies
   - extracting `__NEXT_DATA__` and JSON-LD

### Notes

- `.env` sets `SCRAPER_ENABLE_AGENT`. If it's true, normal runs can reach paid tier 3. Tier 3 was forced off during testing.
- The false positive was confirmed on Medium and Reddit only. The other tier-3 domains are inferred.
- No code was changed during this analysis.
