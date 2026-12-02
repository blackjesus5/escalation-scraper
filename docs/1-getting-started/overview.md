# Escalation-Ladder Scraper: overview

Start here if you are new to this project. This page explains what the scraper does, how it works, how the repository is organised, and what has been built so far and why. For installation see [`docs/1-getting-started/install.md`](install.md); for all options see [`README.md`](../../README.md).

## What it is

A Python web scraper that turns a URL into clean Markdown (or JSON). It tries the cheapest way to fetch a page first and only moves to heavier, slower or paid methods when the site blocks it. It remembers per website which method worked, so the next visit starts there.

It is built to cope with bot protection, in particular Cloudflare, which sits in front of about one in five websites. It does this by looking like one consistent real visitor (a browser-grade network fingerprint, a real stealth browser for challenges), not by attacking or going around Cloudflare. It honours `robots.txt` in crawl mode.

## How it works

```
URL
 │
 ├─ crawl mode only: robots.txt check → dedup → per-domain rate limit (honours Crawl-delay)
 │
 ▼
Orchestrator ── starts at the tier that last worked for this domain (5% of visits re-check cheaper tiers)
 │
 ├─ Tier 0  plain HTTP with Chrome's TLS/HTTP2 fingerprint (curl_cffi)      free, ~1–3 s
 ├─ Tier 1  stealth Chromium + Cloudflare solver (Scrapling, Patchright)    free, ~10–16 s
 ├─ Tier 2  installed Google Chrome + Cloudflare solver (Scrapling)          free, ~20–40 s
 ├─ Tier 3  Browser Use Cloud agent: residential IPs, CAPTCHA solving         paid, off by default
 └─ Tier 4  Firecrawl API: managed proxies                                    paid or keyless free tier, off by default
 │
 each response gets a verdict from the gate (scraper/gate.py):
   ok → done · incomplete → embedded data, else next tier · challenge → next tier
   rate_limited → wait, same tier · blocked_ip → other proxy, then paid tiers · blocked → next tier
 │
 ▼
markitdown → Markdown (PDF, DOCX, XLSX are converted too) · every attempt recorded in meta.trace
```

| Piece | File | What it does |
|---|---|---|
| Tiers | `scraper/tiers/tier0_http.py` … `tier4_api.py` | One way of fetching each. Tier 0 subclasses tier 1, so both share block and PDF handling. |
| Gate | `scraper/gate.py`, `scraper/detect.py` | Gives every response a verdict: ok, incomplete, challenge, rate_limited, blocked_ip or blocked. Reads Cloudflare's 1xxx error codes, `Retry-After`, challenge markers (`cf_chl_opt`, "Just a moment") and the amount of visible text. |
| Orchestrator | `scraper/orchestrator.py` | Runs the ladder and applies the fix for each verdict: wait on a rate limit, switch proxy on an IP ban, stop at the spending cap, fall back to the Wayback Machine. Records `meta.trace`. |
| Tier memory | `scraper/memory.py`, `.scraper_memory.json` | Remembers per domain which tier won. |
| Crawl mode | `scraper/crawl.py`, `scraper/ops/` | Many URLs: robots.txt, deduplication, per-domain rate limiting, sticky proxy per site, retries, resumable checkpoints. |
| Discovery | `scraper/ops/discover.py` | `--discover SITE` lists a site's pages from sitemaps and feeds; `--wayback` fetches archived copies. |
| Benchmark | `scraper/bench.py`, `bench/` | `python -m scraper.bench` scores the ladder on 12 real pages. |
| Output | `scraper/parse.py` | Markdown via markitdown; embedded framework data (`__NEXT_DATA__` …); free CSS-selector field extraction via Scrapling. |
| Settings | `scraper/config.py` | `SCRAPER_*` environment variables or `.env`. |
| CLI | `scraper/cli.py` | `python -m scraper URL`, `--crawl urls.txt`, `--discover`, `--wayback`, `--css`, `--extract`, `--format json`. |
| Claude Code skill | `.claude/skills/scrape/SKILL.md` | Lets Claude Code call the scraper as `/scrape` inside this repository. |
| Portable skill | `skills/escalation-scraper/` | The core of the scraper as a standalone Agent Skill for any assistant; tested against the package's gate in `tests/test_skill.py`. |

About 1,700 lines of Python and 262 offline tests (`python -m pytest -q`).

### Quick start

```bash
cd escalation-scraper && source .venv/bin/activate
python -m scraper https://example.com                         # Markdown to stdout
python -m scraper https://example.com --format json           # includes the winning tier
python -m scraper --crawl urls.txt --out results/ --resume    # many URLs
```

Full setup, including first-time install, is in [`install.md`](install.md); to run it in a container instead, see [`docker.md`](docker.md). The scraper runs entirely free on tiers 0–2; tiers 3 and 4 cost money only if you enable them.

## Repository map

```
Scraper/
  README.md                          front page: what it is, quick start, diagrams
  AGENTS.md                          setup and rules for AI coding assistants
  CHANGELOG.md, LICENSE              version history (links to the full changelog), MIT license
  pyproject.toml, .gitignore         Python package setup
  Dockerfile, docker-compose.yml     container setup; .env.example for settings
  scraper/                           the code, current version (v3.0)
  tests/                             offline tests, mirroring scraper/; fixtures/ = real saved pages
  bench/                             benchmark targets and results
  .claude/                           Claude Code /scrape skill and local preview config
  skills/escalation-scraper/         portable Agent Skill: SKILL.md + one standalone script
  docs/
    README.md                        index of all documents
    1-getting-started/
      overview.md                    ← this file
      install.md                     step-by-step install commands (native)
      docker.md                      running it in Docker
      share-with-others.md           how other people can install it
      changelog.md                   what each version added, file by file
    2-versions/
      v1-escalation-ladder/          2026-07-08  build plan
      v2-crawl-mode/                 2026-07-09  build plan + architecture-pages/ (v2.1)
      v2.2-cloudflare-fixes/         2026-11-16  what changed and why, live results
      v3-layer-aware-ladder/         2026-12-02  design.md + build-plan-phases-1-2.md (built, tag v3.0)
    3-cloudflare-research/           all-summaries.md, sources/ (one file per source), analysis-of-this-scraper.md
    4-teaching-tools/                cloudflare-scraping-course.html, scraper-escalation-map.html (offline)
```

The code is one codebase that changes with each version; each version has a git tag (`v1.0`, `v2.0`, `v2.1`, `v2.2`, `v3.0`), and `git switch --detach <tag>` shows the code exactly as it was.

Not in git: `.env` (your keys and proxies), `.scraper_memory.json` (learned tiers), `storage/` (browser profiles with cookies), `.venv/`.

## History: what was done and why

### v1: the escalation ladder (2026-07-08)
Four tiers (stealth HTTP, Playwright browser, Browser Use agent, Firecrawl), a block detector, the orchestrator, per-domain tier memory, PDF/DOCX conversion and a CLI. Plan: [`docs/2-versions/v1-escalation-ladder/build-plan.md`](../2-versions/v1-escalation-ladder/build-plan.md).

### v2 and v2.1: the crawl layer (2026-07-09)
Memory re-probing (so a site that got easier is rediscovered), free `--css` field extraction, and bulk crawling with robots.txt, deduplication, per-domain rate limiting and a proxy pool; then retries with backoff, file output, resumable crawls and Crawl-delay support. Plan: [`docs/2-versions/v2-crawl-mode/build-plan.md`](../2-versions/v2-crawl-mode/build-plan.md). The animated architecture pages in `docs/` describe this state.

### 2026-11-15/16: Cloudflare research
Twelve links about scraping Cloudflare-protected sites were summarised in depth: vendor guides (ZenRows, ScrapingBee, Browserless, fastCRW, webclaw), community threads (n8n, Reddit), a blog post, a launch post and Cloudflare's own documentation. Two of the pages blocked the normal fetch tool and were fetched with crawl4ai. Result: [`docs/3-cloudflare-research/`](../3-cloudflare-research/).

The sources agree on a few points: a 200 response is not proof you got the page; the TLS and HTTP/2 fingerprint must match a real browser before headers matter; escalate from cheap to expensive; every signal must describe the same browser; old tools (Cloudscraper, the 2023 stealth plugins) no longer work.

### Analysis of this scraper against the research
Comparing the code with the sources turned up two problems:

1. **The block detector rejected good pages and sent them to the paid tier.** It treated the word "captcha" anywhere in the HTML as a block. Google's reCAPTCHA code sits on many normal pages (Medium, Reddit), so successful tier-1 fetches were thrown away and the URL climbed to tier 3, which is paid. The tier memory showed Reddit, uxdesign.cc, awwwards.com, sac-cas.ch and designerup.co as "tier 3 only".
2. **"Tier 1" was not the cheap HTTP tier its docstring claimed.** Scrapling's `StealthyFetcher` is a full stealth browser, so every URL started a browser; the plain-HTTP fast path every source recommends was missing.

The snapshot analysis is [`docs/3-cloudflare-research/analysis-of-this-scraper.md`](../3-cloudflare-research/analysis-of-this-scraper.md).

### v2.2: fixes from the analysis (2026-11-16, merged to `main`)
- **Detector fix** (`scraper/detect.py`): Cloudflare-specific markers always block; generic words only count in the visible text of short pages; text length now ignores scripts, styles and tags; minimum lowered to 100 visible characters. The `cf-mitigated` header is ignored because browser fetches keep it from the challenge response even after a successful solve.
- **Cloudflare solver** (`scraper/tiers/tier1_stealth.py`): tier 1 now calls Scrapling with `solve_cloudflare=True`, which waits out non-interactive challenges and clicks managed Turnstile checkboxes like a person.
- **New tier 0** (`scraper/tiers/tier0_http.py`): plain HTTP through curl_cffi impersonating Chrome. Off with `SCRAPER_ENABLE_HTTP=false`.
- 18 new tests, 106 in total. Stale "tier 3" memory entries were cleared.

Live results with the paid tiers switched off:

| Page | Before | After |
|---|---|---|
| example.com, quotes.toscrape.com | tier 1, ~5 s | tier 0, 2–3 s |
| Medium article | failed (false positive) | tier 0 or 1, 2–11 s |
| sac-cas.ch | tier 3 (paid) | tier 0, 2 s |
| Reddit thread | tier 3 (paid) | tier 0, 2 s, post only (see limits) |
| awwwards.com | tier 3 (paid) | tier 2, 11 s |
| scrapingcourse.com Cloudflare challenge | failed every tier | tier 1, 16 s, Turnstile solved |

### Learning materials
Two interactive pages in [`docs/4-teaching-tools/`](../4-teaching-tools/): the **Cloudflare Scraping Primer** (a ten-lesson course with a request simulator, quiz, error-code decoder and glossary) and the **Scraper Escalation Map** (a visual overview of detection layers, sources and the extended pipeline). An install guide, [`docs/1-getting-started/install.md`](install.md), was added at the same time.

### v3: the layer-aware ladder (2026-11-23 to 2026-12-02, tag `v3.0`)
The research showed that the ladder should work out *why* a request failed and apply the matching fix, instead of always trying the next tier. v3 was built in six phases, each on its own branch and merged into `main`:

1. **Verdicts** (`scraper/gate.py`): every response is classified; rate limits wait and retry the same tier; IP bans skip the free tiers; every attempt goes into `meta.trace`.
2. **Embedded data and pins:** tier 0 answers JavaScript-only pages from the data they carry in their HTML; `SCRAPER_PINS` starts chosen sites at a fixed tier.
3. **Proxy identity and spending cap:** one sticky proxy per site, with the browser's locale and timezone matched to its country; one proxy switch on an IP ban; `SCRAPER_MAX_SPEND_USD` caps paid tiers.
4. **Browser profiles:** one saved profile per site keeps Cloudflare's clearance cookie (first visit 170 s, the next 5 s).
5. **Chrome, XHR and discovery:** tier 2 drives the installed Google Chrome; `SCRAPER_CAPTURE_XHR`; `--discover` and `--wayback`.
6. **Benchmark:** `python -m scraper.bench` and real saved pages under `tests/fixtures/`. First full run: 12 of 12 pages on the free tiers.

Design: [`docs/2-versions/v3-layer-aware-ladder/design.md`](../2-versions/v3-layer-aware-ladder/design.md). What was built and left out, phase by phase: [`changelog.md`](changelog.md).

## Known limits

- **Free datacenter proxies hurt on Cloudflare.** Through them tier 1 failed challenges that pass from a home IP; it now retries once without the proxy, which uses your own IP. Challenge pages then take about 3 minutes.
- **The Cloudflare solver is tested on two practice pages and a few real sites.** Sites with Turnstile on every visit, interactive puzzles or Enterprise bot management may still fail, and Cloudflare changes can break Scrapling's solver until it is updated.
- **Browsers can't open PDFs.** Tier 0 handles documents; if a PDF link only works through a browser tier, it fails.
- **Docker has no tier 2**, because the image has no Google Chrome.
- **Not built from the v3 design:** robots.txt checks for single URLs, decoy detection (Cloudflare's AI Labyrinth), and handing the Cloudflare cookie to tier 0.

## Responsible use

The scraper honours robots.txt in crawl mode (not in single-URL mode), rate-limits per domain, and deliberately does not implement calling a site's origin server around Cloudflare, reverse-engineering Cloudflare's challenge, or pretending to be Googlebot. Whether a site's terms of service allow scraping, and whether the data you collect is personal data, is the user's responsibility. For your own Cloudflare-protected sites, add an allow rule for your crawler in Cloudflare instead of bypassing anything.
