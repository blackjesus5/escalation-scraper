# Scraper v3: Layer-Aware Ladder (design analysis)

**Goal:** Turn the conclusions of the Cloudflare research (`docs/3-cloudflare-research/all-summaries.md`, 10 sources) into a working tool: a scraper that works out *which* detection layer stopped a request and applies the matching fix, instead of escalating blindly to the next tier.

**Recommendation:** Extend this repo into v3. Don't write a new tool. The ladder, tier memory, crawl ops, retry and 106 tests already cover about half of what the research recommends.

**Tech stack:** Python 3.11, Scrapling 0.4.10 (already installed: `AsyncFetcher`, `AsyncStealthySession`, `ProxyRotator`), stdlib `xml.etree`, `json`, `re`. No new dependencies.

**Status:** Analysis only. No code is written yet. Fixes 1–3 from the analysis (detector, `solve_cloudflare`, tier 0) landed on 2026-11-16 and are the starting point.

---

## 1. What the summary concludes, as requirements

| # | Conclusion from the sources | Requirement for the tool |
|---|---|---|
| R1 | A 200 is not success; challenge pages, JS shells and decoys all return 200 (#5 #6 #9 #10) | Every response goes through a gate that classifies it before it counts as a result |
| R2 | Fix the TLS/HTTP2 fingerprint first; headers alone do nothing (#5 #7 #10) | The cheapest network tier impersonates a real browser (done: tier 0) |
| R3 | Escalate cheap → expensive, browser only when needed (#3 #7 #9 #10) | Keep the ladder, but choose the next step based on *why* the last one failed |
| R4 | One consistent identity: UA ↔ TLS ↔ headers ↔ locale ↔ timezone ↔ IP country (#5 #6 #10) | A per-domain identity profile that every tier reads |
| R5 | Solve once, reuse `cf_clearance` with the same IP and UA for about 30 min (#5 #10) | A session vault per domain |
| R6 | Proxies fix only the IP layer; sticky sessions matter (#3 #5 #9 #10) | Sticky proxy per domain, switched only on IP-type failures |
| R7 | 429 / 1015 mean slow down (#2 #5 #6) | Rate limits trigger waiting, never escalation |
| R8 | Cheaper data paths exist: feeds, sitemaps, embedded JSON, XHR, archives (#2 #6 #7) | Try free paths before and alongside the ladder |
| R9 | Paid tools are the last rung (#2 #5 #6) | Paid tiers stay opt-in, with a budget |
| R10 | Stay on the right side: robots.txt, no origin bypass, no Googlebot spoofing (#4 #8 #9) | Policy defaults built in, not left to the caller |

## 2. Options considered

| Option | For | Against | Verdict |
|---|---|---|---|
| A. New standalone tool | Clean slate | Rebuilds the ladder, memory, crawl ops, retry and tests that already work | Rejected |
| B. Thin wrapper around a scraping API (ZenRows, Firecrawl) | Least code; vendor handles Cloudflare | Pays per request for pages a free tier gets in 2 s; the sources put APIs at the last rung | Rejected as the core; kept as tier 4 |
| C. **Extend this repo to v3** | Reuses about half the requirements; Scrapling already provides sessions, proxy rotation, the solver and impersonation | Needs a refactor of the error model (BlockedError → verdicts) | **Chosen** |

## 3. The core change: verdicts instead of "blocked"

Today every failure is a `BlockedError` and the orchestrator does the same thing for all of them: try the next tier. That is the main thing the research argues against. A rate limit needs waiting, an IP ban needs a different IP, a JS shell needs a data extractor, and a challenge needs a browser. Sending all of them up the ladder wastes time and money, and for rate limits it makes the problem worse.

New module `scraper/gate.py` (it absorbs `detect.py`):

```python
class Verdict(Enum):
    OK            # real, complete page
    CHALLENGE     # cf_chl_opt, "Just a moment" title, 403/503 challenge body
    BLOCKED_IP    # 1005-1009, "access denied" on a short page after a clean fingerprint
    BLOCKED_SIG   # 1010, 1020: fingerprint or WAF rule
    RATE_LIMITED  # 429, 1015
    INCOMPLETE    # visible text < 100, SPA shell, known lazy-load markers
    SUSPECT       # passes, but looks like a decoy (off-sitemap, reached by a hidden link)

def classify(status, html, url, ctx) -> tuple[Verdict, str]  # verdict + human-readable reason
```

What the orchestrator does with each verdict:

| Verdict | Action | Layer it addresses |
|---|---|---|
| OK | Return the result | — |
| INCOMPLETE | Run the embedded-data extractor on the same HTML; if it finds data, return it. Otherwise move to the next browser-capable tier | JS rendering |
| CHALLENGE | Jump to the first tier that runs JS (tier 1); after a solve, write the vault | JS challenge, Turnstile |
| RATE_LIMITED | Sleep for `Retry-After` (or backoff), lower the domain's rate, retry the **same** tier; escalate only after N waits | Behaviour / rate |
| BLOCKED_IP | Switch the domain's sticky proxy (and its locale/timezone), retry the same tier once; then go to paid tier 3, which brings residential IPs | IP reputation |
| BLOCKED_SIG | Next tier with a different engine (tier 2 as real Chrome) | Fingerprint / WAF |
| SUSPECT | Return with `meta.suspect = True` and the reason; the crawler doesn't follow its links | AI Labyrinth |

Pseudocode:

```python
async def scrape(url):
    profile = profiles.get(domain(url))
    tier = profile.start_tier()                 # pinned > remembered > cheapest (with re-probe)
    while tier is not None:
        resp = await tiers[tier].fetch(url, identity=profile.identity(), cookies=vault.get(profile))
        verdict, why = gate.classify(resp.status, resp.html, url, profile)
        trace.add(tier, verdict, why, resp.elapsed)
        match verdict:
            case OK | SUSPECT:      profile.record_win(tier); return result(resp, verdict, trace)
            case INCOMPLETE:        if data := extract_embedded(resp.html): return result(data, OK, trace)
                                    tier = next_js_tier(tier)
            case CHALLENGE:         tier = next_js_tier(tier)
            case RATE_LIMITED:      await pacer.wait(domain, resp.retry_after); retries.bump_or_escalate()
            case BLOCKED_IP:        if profile.rotate_proxy(): continue
                                    tier = first_paid_tier()
            case BLOCKED_SIG:       tier = next_engine(tier)
        if tier is a paid tier and budget.exhausted(): break
    raise AllTiersFailed(trace)
```

Each result carries the `trace` (tiers tried, verdicts, reasons, seconds, cost), so a failed URL tells you which layer stopped it.

## 4. Components

### 4.1 Domain profile (evolves `memory.py`)
- **Stored in:** `.scraper_profiles.json`. Migrate the old `.scraper_memory.json`: `{"medium.com": 0}` becomes `{"medium.com": {"tier": 0}}`.
- **Fields:**
  - `tier`: the last winning tier
  - `pinned_tier`: set from config
  - `proxy`
  - `locale`, `timezone`
  - `user_agent`
  - `clearance`: `{value, expires_at, proxy, user_agent}`
  - `recent_verdicts` (last 10)
- **Config:** `SCRAPER_PIN="reddit.com=1,uxdesign.cc=1"` pins a tier for sites where tier 0 returns only part of the page. The current tier 0 trade-off (Reddit comments) is solved by this, not by guessing.
- **Identity:** one `identity()` object. Every tier gets the same user-agent family, locale, timezone and proxy for a domain (R4).

### 4.2 Session vault (R5)
- **Within one crawl:** keep one `AsyncStealthySession` open per domain. Scrapling's session reuses the browser context, so `cf_clearance` and other cookies carry over between pages, and a challenge is solved once.
- **Across runs:** give each domain a persistent `user_data_dir` at `storage/profiles/<domain>/` so the cookie survives restarts.
- **Hand-off to tier 0** (optional, behind `SCRAPER_CLEARANCE_HANDOFF`):
  - Read `cf_clearance` and the browser's user-agent after a successful solve.
  - Send them from tier 0 using **the same proxy** and an `impersonate` target matching the browser's Chrome major version.
  - If the gate returns CHALLENGE on a hand-off request, disable hand-off for that domain until the cookie expires.
  - The sources warn that the cookie is bound to IP *and* fingerprint, so this has to be verified per site. It is not assumed to work.

### 4.3 Tier changes
- **Tier 0:**
  - Takes `cookies` and `proxy` from the profile.
  - Runs `extract_embedded()` on INCOMPLETE pages. It looks for `__NEXT_DATA__`, `__NUXT__`, `window.__INITIAL_STATE__` and `<script type="application/ld+json">`, and returns JSON plus a Markdown rendering of the main text fields (#7).
- **Tier 1:**
  - Passes `locale`, `timezone_id` and the sticky `proxy` from the profile.
  - Keeps `solve_cloudflare=True`.
  - Adds an optional `page_setup` hook that records JSON responses (`page.on("response")`, content-type `application/json`) into `meta.xhr` (#7).
- **Tier 2:** becomes a genuinely different engine, Scrapling `StealthyFetcher(real_chrome=True)`, using the installed Chrome. Today it is plain Playwright, which is weaker than tier 1, so it adds almost nothing.
- **Tiers 3 and 4:** unchanged. They are added to a **budget** (`SCRAPER_MAX_SPEND_USD` per crawl) so a large crawl can't run up costs silently. Note that `.env` currently sets `SCRAPER_ENABLE_AGENT`.

### 4.4 Pacer (evolves `ops/ratelimit.py` + `ops/retry.py`) (R7)
- Remove 429 from the escalate path. 429 and 1015 map to RATE_LIMITED.
- Honour `Retry-After` (seconds or HTTP date), with a cap of 300 s.
- **Adaptive per-domain interval:** double it on each RATE_LIMITED, decay it back toward `crawl_rate_s` after 20 clean responses.
- Add random jitter of ±30% so request timing isn't uniform (#7 #10).

### 4.5 Discovery (new `ops/discover.py`) (R8)
- **In `--crawl` mode, before the ladder:**
  1. Read `Sitemap:` lines from robots.txt (already fetched).
  2. Try `/sitemap.xml`, `/sitemap_index.xml`, `/feed/`, `/rss`, `/atom.xml`.
- **Parsing:** with `xml.etree`. Feed entries become seed URLs, or results directly when the feed carries full content.
- **New flag `--discover <site>`:** expand a site into article URLs without scraping listing pages. This is the n8n thread's HouseCall Pro case.
- **New flag `--wayback`:** when all tiers fail, query `https://archive.org/wayback/available?url=` and fetch the snapshot. Marked `meta.source = "wayback"` with its timestamp (#6).

### 4.6 Validation beyond challenges (R1)
- **Already in place:** INCOMPLETE uses visible-text length.
- **Add lazy-load markers per domain profile**, learned the first time a pinned tier returns much more text than tier 0. Example: store the ratio, then mark tier 0 as INCOMPLETE for that domain.
- **SUSPECT checks:** off-sitemap URL, a link reached only through `rel=nofollow` or hidden elements, or near-duplicate boilerplate across many pages.
- **Scope note:** the crawler currently takes a URL list and doesn't follow links. The AI Labyrinth risk only becomes real if link-following is added, so this has low priority until then.

### 4.7 Policy (R10)
- Check robots.txt in single-URL mode too. Today only `--crawl` checks it. `--no-robots` stays as the explicit override.
- Never implement origin-IP calls, challenge-script reverse-engineering or verified-bot spoofing. Document this in the README.
- For your own sites, document the Cloudflare allow rule: a custom WAF skip rule for a fixed IP or a custom User-Agent (#4).

### 4.8 Observability
- Each `ScrapeResult.meta` gets `trace`, `verdict`, `reason`, `seconds` and `cost_usd`.
- `--crawl` prints a summary at the end:
  - success rate
  - share served per tier
  - median time
  - paid calls
  - failures grouped by verdict

## 5. Evaluation harness (so claims are measured, not asserted)

The vendor benchmarks in the sources (ZenRows, fastCRW) don't publish their site lists. This tool should measure itself openly.

- **`bench/targets.csv`:** `url, category, must_contain`. Categories:
  - static
  - spa
  - lazy
  - cf-challenge (e.g. scrapingcourse.com/cloudflare-challenge)
  - turnstile
  - rate-limit
  - pdf
- **`python -m scraper.bench`:** runs free tiers only by default and writes a table: success % per category, tier distribution, median and p90 seconds, and gate false positives (`must_contain` found while the verdict was not OK).
- **Fixtures:** save trimmed real responses (Medium with the reCAPTCHA badge, Reddit, a solved challenge page, a challenge page, an SPA shell) under `tests/fixtures/` so the gate rules are tested offline against real HTML, not hand-written strings.
- **When to run:** weekly, or after any Scrapling upgrade. Cloudflare changes are the main source of silent breakage.

## 6. Build order

| Phase | Contents | Size | Done when |
|---|---|---|---|
| 1 | `gate.py` verdicts, orchestrator `match` on verdicts, pacer handles 429/1015 with Retry-After | M | Rate-limited URL retries the same tier; all existing tests still pass; new gate tests on fixtures |
| 2 | `extract_embedded()`, `SCRAPER_PIN` | S | Next.js fixture returns JSON from tier 0; Reddit pinned to tier 1 returns comments |
| 3 | Domain profile + identity (proxy, locale, timezone), sticky proxy rotation on BLOCKED_IP, spend budget | M | Profile migration test; BLOCKED_IP rotates proxy once, then goes to paid tier only if enabled and under budget |
| 4 | Session vault: per-domain `AsyncStealthySession` in crawl mode, persistent `user_data_dir`, optional cookie hand-off | M | Crawl of 10 pages on the challenge test site solves once (log shows one solve) |
| 5 | Tier 2 → `real_chrome=True`; XHR capture; discovery (`--discover`, `--wayback`) | M | Bench shows tier 2 wins where tier 1 fails; feed discovery returns article URLs |
| 6 | Bench harness + fixtures + README policy section | S | `python -m scraper.bench` prints the table |

Phases 1 and 2 deliver most of the value: correct behaviour on rate limits, no browser for JS-shell sites, and full content on lazy sites. Later phases are independent of each other.

## 7. Risks

| Risk | Mitigation |
|---|---|
| Cloudflare changes break Scrapling's solver | Pin the Scrapling version; the bench catches a drop; tier 3 and 4 remain as fallbacks |
| Clearance hand-off rejected (curl_cffi's Chrome version ≠ the browser's) | Hand-off is opt-in, verified per domain, auto-disabled on the first CHALLENGE |
| Gate false positives send pages to paid tiers (the bug fixed on 2026-11-16) | Fixture-based tests from real pages; bench reports false positives; paid budget |
| Per-site ML models make one config fail on another site | Per-domain profile and pins; re-probe keeps memory honest |
| Paid spend grows on large crawls | `SCRAPER_MAX_SPEND_USD`, paid tiers off by default, cost in every trace |
| Legal and ToS exposure | robots.txt on by default in both modes; no access-control circumvention features; ToS check stays the user's responsibility |

## 8. What this design deliberately leaves out
- **Calling origin IPs, deobfuscating Cloudflare's challenge, Googlebot spoofing.** These are fragile and move toward defeating access controls (#4 #5).
- **CAPTCHA-farm integration (2Captcha) as a separate tier.** Tier 3 already covers it, and the sources show a token alone is useless without a matching session.
- **Mobile proxies.** They can be added later through the same proxy profile if the bench shows the need.
