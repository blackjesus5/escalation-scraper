# Changelog

What each version added, file by file. Each version has a git tag; `git switch --detach <tag>` shows the code exactly as it was. Documents for each version are in [`docs/2-versions/`](../2-versions/).

## Unreleased

Added:
- `Dockerfile`, `docker-compose.yml`, `.dockerignore`, `.env.example`: run the scraper in a container; output in `./data`
- `docs/1-getting-started/docker.md`, `docs/1-getting-started/share-with-others.md`
- Teaching course: lesson 0 "Web basics" and 38 prerequisite glossary terms (IP, DNS, TCP, HTTP, HTML, DOM, JavaScript, CDN, DDoS, CAPTCHA, VM and more); glossary entries link to Wikipedia

Changed:
- Teaching course: definitions cross-checked against Wikipedia; corrected Cloudflare, Docker (containers share the host kernel), residential proxy (sourcing), XHR interception (also fetch) and hiQ v. LinkedIn (later breach-of-contract ruling and settlement)

## v3.0: layer-aware ladder (2026-12-02, tag `v3.0`)

Design and build plan: [`docs/2-versions/v3-layer-aware-ladder/`](../2-versions/v3-layer-aware-ladder/).

Phase 1, verdicts (branch `feat/v3-phase1`):

Added:
- `scraper/gate.py`: classifies every response as ok, incomplete, challenge, rate_limited, blocked_ip or blocked; reads Cloudflare 1xxx codes and `Retry-After`
- `tests/test_gate.py`

Changed:
- `scraper/orchestrator.py`: waits and retries the same tier on rate limits; skips the free tiers on IP bans; records `meta.trace`
- `scraper/result.py`: `BlockedError` carries `verdict`, `retry_after`, `trace`
- `scraper/tiers/tier1_stealth.py`, `tier2_browser.py` (and tier 0 through tier 1): raise verdicts
- `scraper/detect.py`: `is_blocked()` uses the gate
- `scraper/config.py`: `SCRAPER_RATE_LIMIT_RETRIES`, `SCRAPER_RATE_LIMIT_WAIT_S`
- `scraper/cli.py`: prints the trace when every tier fails
- tests: 106 → 140

Phase 2, embedded data and pinned tiers (same branch):

Changed:
- `scraper/parse.py`: `extract_embedded()` reads `__NEXT_DATA__`, `__NUXT_DATA__`, `window.__INITIAL_STATE__` and JSON-LD from the HTML
- `scraper/tiers/tier0_http.py`: answers JavaScript-only pages from that embedded data instead of escalating (`meta.source = "embedded"`)
- `scraper/config.py`, `scraper/orchestrator.py`: `SCRAPER_PINS` starts chosen sites (and their subdomains) at a fixed tier
- `.env.example`, `docs/1-getting-started/install.md`: new settings
- tests: 140 → 155

Phase 3, proxy identity and spend cap (branch `feat/v3-phase3`):

Changed:
- `scraper/ops/proxies.py`: sticky proxy per site instead of round-robin; `#cc` country tag on each entry sets locale and timezone
- `scraper/tiers/tier1_stealth.py`: passes proxy, `locale`, `timezone_id` to the browser; `tier0_http.py`: proxy only
- `scraper/orchestrator.py`: on an IP ban, moves the site to another proxy and retries once before the paid tiers; skips paid tiers past `SCRAPER_MAX_SPEND_USD` (trace verdict `skipped`)
- `scraper/tiers/tier3_agent.py`, `tier4_api.py`: `cost_usd` (tier 3 at its $0.50 cap; tier 4 not counted)
- `scraper/config.py`: `SCRAPER_MAX_SPEND_USD` (default 2.0)
- tests: 155 → 171

Phase 5, Chrome, XHR and discovery (branch `feat/v3-phase5`):

Added:
- `scraper/ops/discover.py`: `--discover SITE` prints page URLs from robots.txt `Sitemap:` lines, `/sitemap.xml`, `/sitemap_index.xml` (indexes and `.gz` followed) and `/feed/`, `/rss`, `/atom.xml`; same site only; `--limit` (default 1000)
- `--wayback` / `SCRAPER_WAYBACK`: when every tier fails, the Internet Archive's latest snapshot (`meta.source = "wayback"`, `meta.timestamp`, tier `-1`)

Changed:
- `scraper/tiers/tier2_browser.py`: tier 2 is Scrapling with the installed Google Chrome (`real_chrome=True`) instead of Crawlee's Playwright Chromium; it shares tier 1's proxy, profile (own `chrome/` folder), solver and direct-retry code. Not available in Docker (no Chrome in the image)
- `SCRAPER_CAPTURE_XHR=true`: browser tiers keep the page's JSON XHR/fetch responses in `meta.xhr` (max 20, under 1 MB each)
- `scraper/tiers/tier1_stealth.py`: also retries without the proxy when the proxied fetch throws (a Cloudflare solve through a proxy left the page mid-navigation)
- `pyproject.toml`: Crawlee removed
- tests: 202 → 222

Not built: automatic discovery inside `--crawl` (pipe `--discover` into `--crawl -` instead); using feed text directly as results.

Phase 6, benchmark (branch `feat/v3-phase6`):

Added:
- `scraper/bench.py`, `bench/targets.csv`: `python -m scraper.bench` measures success per category; first run in `bench/results/2026-12-02.md` (10 of 12, free tiers)
- `tests/fixtures/`, `tests/test_gate_fixtures.py`: the gate tested on real saved pages; one known miss (scrapingcourse.com's JavaScript product page passes as ok at tier 0) is a strict expected failure

Changed:
- `scraper/orchestrator.py`: a tier's leftover network error (e.g. a curl timeout through a dead proxy) is an `error` step and the ladder moves on, instead of crashing the scrape or crawl
- tests: 181 → 194 (+1 expected failure)
- `scraper/gate.py`: tier 0 now treats a short page that visibly asks for JavaScript as incomplete, fixing the gate miss above (browser tiers ignore the notice, since rendered pages can keep it next to the content); tests: 202, no expected failures

Not built: a rate-limit target (no public page rate-limits on demand) and the design's "gate false positive" count (failed attempts keep no HTML); "wrong page" measures the opposite mistake instead.

Phase 4, browser profiles (branch `feat/v3-phase4`):

Changed:
- `scraper/tiers/tier1_stealth.py`: one persistent browser profile per site in `storage/profiles/<site>/` (`SCRAPER_PROFILE_DIR`, empty = off). Cloudflare's `cf_clearance` cookie survives between pages and runs: on scrapingcourse.com's challenge page the first visit took 170 s, the second 5.2 s. Fetches for the same site queue, since Chromium can't open one profile twice
- `scraper/tiers/tier3_agent.py`: Browser Use API errors (e.g. 402, out of credits) end the ladder with a trace instead of crashing the CLI
- `scraper/tiers/tier1_stealth.py`: when a Cloudflare challenge fails through the proxy, tier 1 retries once without it (`meta.proxy = "skipped after challenge"`); tier 0 does not, since it can't solve challenges
- tests: 171 → 181

Checked and not built:
- Handing `cf_clearance` to tier 0: curl_cffi has no `chrome149` target to match the browser, and with the newest it has (`chrome`) the cookie got 403.
- One open browser session per site during `--crawl`: the profile already keeps the cookies; a kept-open session would only save browser start-up time.

Found: through a free Webshare (datacenter) proxy, tier 1 did not pass the same Cloudflare challenge in two tries; without a proxy it did. Hence the direct retry above.

Left out of the design's phase 3: no `.scraper_profiles.json`/`DomainProfile` migration. The proxy choice is a hash of the domain, so it is the same every run without being stored; only a rotation after a ban resets when the run ends.

## v2.2: Cloudflare fixes (2026-11-16, tag `v2.2`)

Added:
- `scraper/tiers/tier0_http.py`: tier 0, plain HTTP with Chrome's TLS/HTTP2 fingerprint (curl_cffi)
- `tests/tiers/test_tier0_http.py`
- `docs/1-getting-started/install.md`, `docs/1-getting-started/overview.md`, `docs/1-getting-started/changelog.md`
- `docs/3-cloudflare-research/`, `docs/4-teaching-tools/`, `docs/2-versions/`

Changed:
- `scraper/detect.py`: no more false positives from reCAPTCHA code; visible-text checks
- `scraper/tiers/tier1_stealth.py`: Cloudflare solver on (`solve_cloudflare=True`)
- `scraper/config.py`: `enable_http`
- `scraper/orchestrator.py`: tier 0 in the ladder, shared proxy pool
- tests for all of the above (88 → 106)

Details: [`docs/2-versions/v2.2-cloudflare-fixes/`](../2-versions/v2.2-cloudflare-fixes/).

## v2.1: crawl polish (2026-07-09, tag `v2.1`)

Added:
- `scraper/ops/retry.py`: retries with exponential backoff on network errors
- `tests/test_retry.py`

Changed:
- `scraper/crawl.py`, `scraper/cli.py`: `--out`, `--resume`, `--concurrency`, `--rate`
- `scraper/ops/robots.py`, `scraper/ops/ratelimit.py`: Crawl-delay support
- `scraper/orchestrator.py`, `scraper/config.py`: retry wiring and settings

Later docs: animated architecture walkthroughs, now in `docs/2-versions/v2-crawl-mode/architecture-pages/`; `.claude/launch.json`.

## v2.0: ops layer (2026-07-09, tag `v2.0`)

Added:
- `scraper/crawl.py`: bulk crawler (dedup, robots.txt, rate limiting, concurrency)
- `scraper/ops/proxies.py`, `scraper/ops/ratelimit.py`, `scraper/ops/robots.py`
- `tests/conftest.py`, `tests/test_crawl.py`, `tests/ops/`

Changed:
- `scraper/memory.py`: re-probe rate
- `scraper/cli.py`: `--css`, `--crawl`
- `scraper/tiers/tier3_agent.py`: Browser Use Cloud API, structured extraction, profile/proxy options
- `scraper/tiers/tier4_api.py`: keyless free tier
- `scraper/config.py`, `scraper/orchestrator.py`, `scraper/result.py`, tiers 1–2

## v1.0: escalation ladder (2026-07-08, tag `v1.0`)

Added:
- `scraper/result.py`: `ScrapeResult`, `BlockedError`
- `scraper/detect.py`: block and binary detection
- `scraper/parse.py`: Markdown conversion, CSS field extraction
- `scraper/config.py`: settings with tier gating
- `scraper/tiers/base.py`, `tier1_stealth.py`, `tier2_browser.py`, `tier3_agent.py`, `tier4_api.py`
- `scraper/orchestrator.py`: the escalation ladder
- `scraper/memory.py`: per-domain tier memory
- `scraper/cli.py`, `scraper/__main__.py`
- `.claude/skills/scrape/SKILL.md`: Claude Code `/scrape` skill
- `pyproject.toml`, `README.md`, tests for every module
