# v2.2: Cloudflare fixes (built 2026-11-16, tag `v2.2`, current version)

Built from the findings of the [Cloudflare research](../../3-cloudflare-research/), specifically the [analysis of this scraper](../../3-cloudflare-research/analysis-of-this-scraper.md).

## What the analysis found

1. **The block detector threw away good pages.** Any page containing the word "captcha" counted as blocked. Google's reCAPTCHA code sits on many normal pages (Medium, Reddit), so successful fetches were discarded and the URL climbed to tier 3, which is paid. Tier memory showed Reddit, uxdesign.cc, awwwards.com, sac-cas.ch and designerup.co as "tier 3 only".
2. **There was no plain-HTTP fast path.** "Tier 1" was described as stealth HTTP, but Scrapling's `StealthyFetcher` is a full stealth browser, so every URL started Chromium.

## What changed

| Change | File | Detail |
|---|---|---|
| Detector fix | `scraper/detect.py` | Cloudflare markers (`cf_chl_opt`, "Just a moment" and "Attention Required" titles) always block. Generic words ("captcha", "access denied", "verify you are human") only count in the visible text of pages under 1,500 characters. Text length ignores scripts, styles and tags; minimum 100 visible characters. The `cf-mitigated` header is not used, because browser fetches keep it after a successful solve. |
| Cloudflare solver | `scraper/tiers/tier1_stealth.py` | `solve_cloudflare=True`: waits out non-interactive challenges, clicks managed Turnstile like a person. Docstring corrected. |
| New tier 0 | `scraper/tiers/tier0_http.py` | Plain HTTP through curl_cffi impersonating Chrome; subclasses tier 1 for block, PDF and proxy handling. `SCRAPER_ENABLE_HTTP=false` turns it off. |
| Config, wiring | `scraper/config.py`, `scraper/orchestrator.py` | `enable_http`; tier 0 shares the proxy pool. |
| Tests | `tests/test_detect.py`, `tests/tiers/test_tier0_http.py`, `tests/tiers/test_tier1_stealth.py`, `tests/test_config.py`, `tests/test_orchestrator.py` | 88 → 106 tests, including the real false positives as cases. |
| Install guide | `docs/1-getting-started/install.md` | Step-by-step setup for free and paid tiers and optional tools. |

## Live results (paid tiers switched off)

| Page | Before | After |
|---|---|---|
| example.com, quotes.toscrape.com | tier 1, ~5 s | tier 0, 2–3 s |
| Medium article | failed | tier 0 or 1, 2–11 s |
| sac-cas.ch | tier 3 (paid) | tier 0, 2 s |
| Reddit thread | tier 3 (paid) | tier 0, 2 s, post without comments |
| awwwards.com | tier 3 (paid) | tier 2, 11 s |
| scrapingcourse.com Cloudflare challenge | failed every tier | tier 1, 16 s, Turnstile solved |

## Known limits carried into v3

Tier 0 cannot see content that loads later through JavaScript (Reddit comments); a 429 still escalates instead of waiting; every tier-1 fetch solves the challenge again; proxies rotate per request. All four are addressed in the [v3 plan](../v3-layer-aware-ladder/).
