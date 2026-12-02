# Escalation-Ladder Scraper

One scraper, five tiers. Tries the cheapest fetch first, escalates only when blocked.

New here? Read [`docs/1-getting-started/overview.md`](docs/1-getting-started/overview.md) first: how it works, the repository map, and what has been built so far. What each version added is in [`docs/1-getting-started/changelog.md`](docs/1-getting-started/changelog.md); all documents, grouped by version, are indexed in [`docs/README.md`](docs/README.md).

## Repository structure

```
Scraper/
  README.md                          this page: what it is, options, configuration
  pyproject.toml, .gitignore         Python package setup
  Dockerfile, docker-compose.yml     run it in a container (see docs/1-getting-started/docker.md)
  .env.example                       template for optional settings and API keys
  scraper/                           the code, current version (v2.2)
    tiers/                           one file per fetch tier (0 HTTP … 4 Firecrawl)
    ops/                             crawl helpers: robots.txt, rate limit, proxies, retry
  tests/                             offline tests, mirroring scraper/
  .claude/                           Claude Code /scrape skill
  docs/
    1-getting-started/               overview, install (native and Docker), sharing, changelog
    2-versions/                      one folder per version: v1, v2 (crawl mode), v2.2 (current), v3 (planned)
    3-cloudflare-research/           summaries of 10 sources on scraping Cloudflare sites + analysis of this scraper
    4-teaching-tools/                offline course and visual map (open the .html files in a browser)
  ui-design-research/                UI design reference library collected with the scraper (separate use)
```

| Folder | Start with |
|---|---|
| [`docs/1-getting-started/`](docs/1-getting-started/) | [`overview.md`](docs/1-getting-started/overview.md), then [`install.md`](docs/1-getting-started/install.md) or [`docker.md`](docs/1-getting-started/docker.md); to give it to others: [`share-with-others.md`](docs/1-getting-started/share-with-others.md) |
| [`docs/2-versions/`](docs/2-versions/) | the README in each version folder; v3 has [`design.md`](docs/2-versions/v3-layer-aware-ladder/design.md) and [`build-plan-phases-1-2.md`](docs/2-versions/v3-layer-aware-ladder/build-plan-phases-1-2.md) |
| [`docs/3-cloudflare-research/`](docs/3-cloudflare-research/) | [`all-summaries.md`](docs/3-cloudflare-research/all-summaries.md) |
| [`docs/4-teaching-tools/`](docs/4-teaching-tools/) | [`cloudflare-scraping-course.html`](docs/4-teaching-tools/cloudflare-scraping-course.html) |
| [`ui-design-research/`](ui-design-research/) | [`README.md`](ui-design-research/README.md), then [`learnings.md`](ui-design-research/learnings.md) |

Each version is tagged in git (`v1.0`, `v2.0`, `v2.1`, `v2.2`); `git switch --detach v1.0` shows the code as it was.

## Architecture

For a visual, animated overview of the architecture as of v2.1 (tiers 1–4, before tier 0 was added in v2.2), open [`docs/2-versions/v2-crawl-mode/architecture-pages/architecture-overview-latest.html`](docs/2-versions/v2-crawl-mode/architecture-pages/architecture-overview-latest.html) in a browser. For the current state including tier 0 and the Cloudflare solver, see [`docs/1-getting-started/overview.md`](docs/1-getting-started/overview.md) and the teaching tools in [`docs/4-teaching-tools/`](docs/4-teaching-tools/).

## Install

Two ways: a native Python install (below and [`install.md`](docs/1-getting-started/install.md)) or Docker, which needs nothing but Docker:

    docker compose build
    docker compose run --rm scraper https://example.com      # see docs/1-getting-started/docker.md

Native install:

Full step-by-step commands (prerequisites, optional tools, checks): see [`docs/1-getting-started/install.md`](docs/1-getting-started/install.md).

    pip install -e ".[browser,dev]"        # free tiers (0, 1, 2)
    scrapling install                      # browsers for tiers 0-1
    # tier 2 needs Google Chrome installed (brew install --cask google-chrome)
    pip install -e ".[browser,agent,api]"  # add paid tiers (3 + 4)

## Configure (optional, for tiers 3–4)

Create `.env`:

    SCRAPER_ENABLE_AGENT=true
    SCRAPER_BROWSER_USE_API_KEY=bu-...
    SCRAPER_ENABLE_API=true
    SCRAPER_FIRECRAWL_API_KEY=fc-...            # optional — omit for keyless free tier
    SCRAPER_MAX_SPEND_USD=2.0                  # paid cap per run or crawl; each tier 3 attempt counts $0.50

Tier 3 (Browser Use Cloud) extras, all optional:

    SCRAPER_AGENT_PROFILE_ID=...               # reuse a logged-in profile for gated sites
    SCRAPER_AGENT_PROXY_COUNTRY=us             # force residential proxy country
    SCRAPER_AGENT_WORKSPACE_ID=...             # required if caching scripts
    SCRAPER_AGENT_CACHE_SCRIPT=true            # replay cached script on repeat runs (cost saver)

Ops / crawl options, all optional:

    SCRAPER_REPROBE_RATE=0.05                  # fraction of visits that retry the cheap tier (memory downgrade)
    SCRAPER_PROXIES=http://p1:8080#de,http://p2#us  # sticky proxy per site for tiers 0-1; #cc = country
    SCRAPER_CRAWL_CONCURRENCY=4                # URLs fetched at once during --crawl
    SCRAPER_CRAWL_RATE_S=1.0                   # min seconds between requests to one domain
    SCRAPER_RESPECT_CRAWL_DELAY=true           # honor robots.txt Crawl-delay when larger than the rate
    SCRAPER_RETRY_ATTEMPTS=3                   # tries per tier on transient network errors (1 = no retry)
    SCRAPER_PINS=reddit.com=1,uxdesign.cc=1    # start these sites at tier 1 (full JS content)
    SCRAPER_PROFILE_DIR=storage/profiles       # browser profile per site (keeps Cloudflare cookies); empty = off
    SCRAPER_CAPTURE_XHR=false                  # true: browser tiers save the page's JSON requests in meta.xhr
    SCRAPER_RATE_LIMIT_RETRIES=2               # waits on 429/1015 before escalating
    SCRAPER_RATE_LIMIT_WAIT_S=5                # first wait when no Retry-After is sent

### Free proxies

Public free proxy lists are unreliable and insecure — don't hardcode them. For a
dependable free pool, sign up for **Webshare** (free tier: 10 rotating proxies) and paste
them into `SCRAPER_PROXIES` as `http://user:pass@host:port#cc` (comma-separated), where
`#cc` is the country Webshare lists for that proxy (`#us`, `#de`, ...). Each site always
uses the same proxy, so it sees one visitor rather than ten; the country tag sets tier 1's
browser language and timezone to match the IP. Tiers 0 and 1 route through it. Free
proxies are datacenter IPs, which Cloudflare often flags: they spread load and give a
second IP after a ban, but they do not beat IP-reputation blocks. Tier 3 (Browser Use
Cloud) brings its own residential proxies for that.

## Use

    python -m scraper https://example.com
    python -m scraper https://example.com --format json
    python -m scraper https://shop.com/item --extract "name,price,rating"   # typed JSON (paid agent)
    python -m scraper https://shop.com/item --css "name=.title,price=.price" # typed JSON (free selectors)
    python -m scraper --crawl urls.txt                                       # bulk crawl -> JSONL
    cat urls.txt | python -m scraper --crawl -                               # URLs from stdin
    python -m scraper --crawl urls.txt --out results/ --resume               # write files, resumable
    python -m scraper --crawl urls.txt --css "name=.title,price=.price"      # bulk + structured fields
    python -m scraper --crawl urls.txt --concurrency 8 --rate 0.5            # tune speed
    python -m scraper --discover example.com > urls.txt                      # page URLs from sitemaps + feeds
    python -m scraper --discover example.com | python -m scraper --crawl -   # discover, then crawl
    python -m scraper https://example.com/old-page --wayback                 # archive copy if every tier fails

## Tiers

0. Scrapling HTTP (curl_cffi) — cheapest, Chrome TLS/HTTP2 fingerprint, no browser;
   can't run JS, so challenge pages and JS-only pages escalate (`SCRAPER_ENABLE_HTTP=false` to skip)
1. Scrapling stealth Chromium — runs JS, solves Cloudflare interstitial/Turnstile (`solve_cloudflare`)
2. Scrapling with your installed Google Chrome (`real_chrome=True`): a real Chrome
   fingerprint for sites that block tier 1's Chromium; same proxy, profile and solver handling
3. Browser Use Cloud agent — logins, CAPTCHAs, residential proxies, structured
   extraction (needs BROWSER_USE_API_KEY, paid per run, capped at $0.50/run)
4. Firecrawl API — managed proxies for hardest sites. With a key: SDK (proxies,
   higher limits). Without a key: keyless free tier over REST (rate-limited).

## How failures are handled (v3)

Every response is classified by `scraper/gate.py`:

| Verdict | Example | What the ladder does |
|---|---|---|
| ok | real page | return it |
| incomplete | JS shell, under 100 visible chars | next tier |
| challenge | "Just a moment", `cf_chl_opt` | next tier (a browser tier) |
| rate_limited | HTTP 429, Cloudflare 1015 | wait (Retry-After, else 5 s, 10 s, ...), retry the same tier, up to `SCRAPER_RATE_LIMIT_RETRIES` times (default 2; base wait `SCRAPER_RATE_LIMIT_WAIT_S`, default 5) |
| blocked_ip | Cloudflare 1005–1009 | move the site to another proxy and retry the same tier once (needs 2+ proxies); then skip the free tiers and go to tier 3/4 if enabled and within `SCRAPER_MAX_SPEND_USD` |
| blocked | 403, 1010, 1020 | next tier |

Tier 0 answers JavaScript-rendered pages from embedded framework data (`__NEXT_DATA__`, `__NUXT_DATA__`, `window.__INITIAL_STATE__`) when present; the result has `meta.source = "embedded"` and the data in `json`.

`--format json` output carries `meta.trace`: one entry per attempt with tier, verdict, reason and seconds. When every tier fails, the CLI prints the same lines to stderr.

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
domain's `robots.txt` (including `Crawl-delay`), dedups repeat URLs, rate-limits per domain
(default 1s), retries transient network errors, and runs up to 4 concurrently. A URL that
all tiers fail is skipped, not fatal. Default output is one JSON object per line (`url`,
`tier`, `status`, `markdown`).

Flags:

- `--out DIR` — write one `.md` per URL plus a combined `results.jsonl` into `DIR`
  (progress prints to stderr) instead of streaming JSONL to stdout.
- `--resume` — checkpoint every completed URL and skip it on a rerun, so an interrupted
  crawl of thousands of URLs continues where it stopped (failed URLs are retried).
- `--css "name=.sel,..."` — attach free selector-extracted fields to each record.
- `--concurrency N` / `--rate SECONDS` — override the parallelism and per-domain gap.
- `--no-robots` — skip robots.txt fetching/enforcement.

## Benchmark

    python -m scraper.bench --out bench/results/$(date +%F).md   # free tiers, ~10 min
    python -m scraper.bench --cold                                # without saved browser profiles

Runs the pages in [`bench/targets.csv`](bench/targets.csv) (static, JavaScript, lazy
loading, Cloudflare challenge, antibot, PDF, big sites) one at a time from tier 0, and
prints success, "wrong page" (accepted a page missing the expected text), tier mix and
timings per category. Run it weekly or after a Scrapling upgrade. Results so far:
[`bench/results/`](bench/results/).

## Known limitations

- **`--css` needs HTML.** It works on tiers 1–2 (which carry source HTML). If a page only
  succeeds at tier 3/4 there's no HTML to select against — use `--extract` instead.
- **Free proxies can make Cloudflare worse.** A free datacenter proxy failed a challenge
  that passed without it. So when a challenge fails through the proxy, tier 1 tries once
  more from your own IP (`meta.proxy = "skipped after challenge"`). That retry uses your
  real IP, so leave `SCRAPER_PROXIES` empty if the proxies are meant to hide it.
- **Hardest sites still need paid help.** IP-reputation blocks (DataDome, Cloudflare
  Turnstile) require residential proxies. Tier 3 (Browser Use Cloud) covers most via
  its residential proxies + CAPTCHA solving; tier 4 (Firecrawl) is the last fallback.
  Both are off by default.

Done in v2.1 (previously listed as backlog): the tier-1 proxy path is verified to route
through configured proxies (`SCRAPER_PROXIES`, comma-separated); `--out` writes per-URL
Markdown files plus `results.jsonl`; `--resume` checkpoints and resumes interrupted crawls;
transient network errors are retried with exponential backoff (`SCRAPER_RETRY_ATTEMPTS`);
robots.txt `Crawl-delay` is honored; `--crawl` accepts `--css` for bulk structured output;
and `--concurrency`/`--rate` expose the speed knobs.

Done in v2: TierMemory downgrades via `SCRAPER_REPROBE_RATE`; `--css` gives free CLI
selector extraction; `--crawl` adds the bulk ops layer (queue, dedup, robots.txt,
per-domain rate limiting, proxy pool).
