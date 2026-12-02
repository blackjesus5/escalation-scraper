# Escalation Scraper

**A Python web scraper that turns any URL into clean Markdown or JSON, and gets through Cloudflare and other bot protection by acting like one consistent, real visitor.** It always tries the cheapest way first (a plain HTTP request with Chrome's network fingerprint) and starts a stealth browser, your own Chrome, or a paid service only when a site refuses. When a site refuses, it works out *why* (rate limit, IP ban, challenge page, empty JavaScript shell) and applies the matching fix.

[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-3776ab)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)
[![Tests: 262 passing](https://img.shields.io/badge/tests-262%20passing-brightgreen)](tests/)
[![Agent Skill](https://img.shields.io/badge/Agent%20Skill-SKILL.md-8a63d2)](skills/escalation-scraper/)
[![Benchmark: 12/12](https://img.shields.io/badge/benchmark-12%2F12%20pages-brightgreen)](bench/results/)
[![Version 3.0](https://img.shields.io/badge/version-3.0-blue)](CHANGELOG.md)

```bash
$ python -m scraper https://quotes.toscrape.com/js/ --format json
{
  "url": "https://quotes.toscrape.com/js/",
  "tier": 1,
  "status": 200,
  "markdown": "# Quotes to Scrape\n\n“The world as we have created it is a process of our thinking…” by Albert Einstein …",
  "meta": {
    "attempts": [0, 1],
    "trace": [
      {"tier": 0, "verdict": "incomplete", "reason": "tier0 incomplete: only 91 visible characters (status=200)", "seconds": 1.1},
      {"tier": 1, "verdict": "ok", "reason": "", "seconds": 16.8}
    ]
  }
}
```

Use it to read pages into an LLM or a RAG pipeline, collect data from many pages, or archive content as Markdown. Tiers 0 to 2 are free and need no API keys.

**Contents:** [Quick start](#quick-start) · [Use it with your AI assistant](#use-it-with-your-ai-assistant) · [Use it as an AI skill](#use-it-as-an-ai-skill) · [How it works](#how-it-works) · [Usage](#usage) · [Options and settings](#options-and-settings) · [Benchmark](#benchmark) · [Progress](#progress) · [Project structure](#project-structure) · [Responsible use](#responsible-use)

## Quick start

You need Python 3.11 or newer and Git. Google Chrome is optional (it enables tier 2).

```bash
git clone https://github.com/blackjesus5/escalation-scraper.git
cd escalation-scraper
python3 -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -e ".[browser,dev]"
scrapling install                                       # downloads the stealth browser for tier 1
python -m scraper https://example.com                   # prints the page as Markdown
```

Check that everything works: `python -m pytest -q` runs about 260 tests offline in about 5 seconds.

**With Docker instead** (nothing to install except Docker; output lands in `./data`):

```bash
git clone https://github.com/blackjesus5/escalation-scraper.git && cd escalation-scraper
docker compose build
docker compose run --rm scraper https://example.com
```

Step-by-step guides: [native install](docs/1-getting-started/install.md) · [Docker](docs/1-getting-started/docker.md) · [three ways to share it](docs/1-getting-started/share-with-others.md).

## Use it with your AI assistant

An AI coding assistant (Claude Code, Codex, Cursor, GitHub Copilot, Gemini and others) can install and run the scraper for you. [`AGENTS.md`](AGENTS.md) tells the assistant how to set it up, test it and use it, and what it must not do. Paste this into your assistant:

```text
Set up the web scraper from https://github.com/blackjesus5/escalation-scraper on this computer.
Clone it, then follow the "Set it up" steps in its AGENTS.md exactly, and check that the tests pass.
Then scrape https://example.com with it and show me the Markdown.
Afterwards, explain in two sentences how I use it on my own URLs.
```

Then ask for what you need in plain words, for example *"scrape these 50 product pages into one folder of Markdown files"* or *"list every article on example.com and save them as Markdown"*. In Claude Code, the repository also ships a `/scrape` command.

## Use it as an AI skill

If you only want your AI assistant to be able to read web pages, you don't need the whole repository. [`skills/escalation-scraper/`](skills/escalation-scraper/) is a self-contained [Agent Skill](https://agentskills.io): a `SKILL.md` that tells the assistant when and how to use it, and one Python script with the core of the scraper. It covers tier 0 (Chrome's network fingerprint and the page's embedded data), tier 1 (stealth browser with the Cloudflare solver), the verdict gate, rate-limit waits, and PDF and Office conversion. It needs two packages; the browser is optional.

| Where | How to install |
|---|---|
| Claude Code | Copy the folder: `cp -r skills/escalation-scraper ~/.claude/skills/` (or into a project's `.claude/skills/`) |
| Claude apps (claude.ai, desktop) | Zip the `escalation-scraper` folder and upload it under Settings → Capabilities → Skills |
| Other agents that read `SKILL.md` | Put the folder where the agent loads skills from |
| Any terminal | `pip install curl_cffi "markitdown[pdf]"`, then `python skills/escalation-scraper/scripts/scrape.py URL` |

For a skill, the full tool's crawl mode, sticky proxies, saved browser profiles, discovery and Wayback fallback stay in the repository; the skill links to it.

## How it works

### The ladder

Every URL goes down a ladder of tiers, cheapest first. The first tier that works ends the climb. The scraper remembers which tier worked for each site, so the next visit starts there.

```mermaid
flowchart TD
    U(["URL"]) --> S{"Start tier<br/>memory or pin"}
    S --> T0["<b>Tier 0</b> · plain HTTP with Chrome's TLS fingerprint<br/>free · about 3 s"]
    T0 -->|refused or empty| T1["<b>Tier 1</b> · stealth Chromium + Cloudflare solver<br/>free · about 15 s"]
    T1 -->|refused| T2["<b>Tier 2</b> · your installed Google Chrome<br/>free · about 30 s"]
    T2 -->|refused| T3["<b>Tier 3</b> · Browser Use cloud agent<br/>paid · off by default"]
    T3 -->|refused| T4["<b>Tier 4</b> · Firecrawl API<br/>paid or keyless · off by default"]
    T4 -->|refused| W["<b>--wayback</b> · Internet Archive copy<br/>optional"]
    T0 & T1 & T2 & T3 & T4 & W -->|ok| R(["Markdown or JSON<br/>+ meta.trace"])
```

| Tier | How it fetches | What it gets past | Cost |
|---|---|---|---|
| 0 | HTTP through [curl_cffi](https://github.com/lexiforest/curl_cffi), impersonating Chrome's TLS and HTTP/2 fingerprint | TLS fingerprinting; reads the data JavaScript sites embed in their HTML | free, ~3 s |
| 1 | [Scrapling](https://github.com/D4Vinci/Scrapling)'s stealth Chromium (Patchright) with its Cloudflare solver | JavaScript challenges, Turnstile, headless-browser checks | free, ~15 s |
| 2 | The same, driving your installed Google Chrome | sites that flag the bundled Chromium | free, ~30 s |
| 3 | [Browser Use](https://browser-use.com) cloud agent | IP reputation (residential IPs), CAPTCHAs, logins | paid, capped |
| 4 | [Firecrawl](https://firecrawl.dev) API | managed proxies and anti-bot | paid or keyless free tier |

### What happens when a site refuses

Every response goes through a gate that names the reason for a refusal. Each reason gets its own fix. Moving up a tier is the wrong answer to most of them: it makes a rate limit worse, and an IP ban follows you to every tier that uses the same IP.

```mermaid
flowchart LR
    R["Response"] --> G{"Gate<br/>scraper/gate.py"}
    G -->|ok| OK(["Return the page"])
    G -->|incomplete<br/>empty JS shell| E["Tier 0 reads embedded JSON<br/>else next tier"]
    G -->|challenge<br/>Just a moment| C["Next tier: a browser solves it<br/>retry once without proxy"]
    G -->|rate_limited<br/>429, 1015| RL["Wait for Retry-After<br/>retry the same tier"]
    G -->|blocked_ip<br/>1005 to 1009| IP["Switch proxy once<br/>then paid tiers"]
    G -->|blocked<br/>403, 1010, 1020| B["Next tier"]
```

Every attempt is written to `meta.trace`, so you can see which tier stopped where and why.

### One consistent visitor

Bot protection compares many signals and blocks a visitor when they disagree. The scraper keeps them consistent:

- **Network fingerprint:** TLS and HTTP/2 match a real Chrome, before any header is sent.
- **One identity per site:** with proxies, each site always gets the same one, and the browser's language and timezone match the proxy's country.
- **Saved browser profile per site:** a solved Cloudflare challenge stays solved. Measured: 170 s on the first visit, 5 s on the next.
- **Polite pace:** in crawl mode it follows robots.txt and Crawl-delay. It sends at most one request per second per site by default, and it waits when a site rate-limits it.

## Usage

```bash
python -m scraper https://example.com                                # Markdown
python -m scraper https://example.com --format json                  # JSON with meta.trace
python -m scraper https://example.com/report.pdf                     # PDF, DOCX, XLSX become Markdown
python -m scraper https://shop.com/item --css "name=.title,price=.price"  # fields by CSS selector (free)
python -m scraper https://shop.com/item --extract "name,price,rating"    # fields by AI agent (paid)

python -m scraper --crawl urls.txt                                   # many URLs → JSON lines
python -m scraper --crawl urls.txt --out results/ --resume           # one .md per page, resumable
python -m scraper --discover example.com > urls.txt                  # a site's pages from sitemaps and feeds
python -m scraper --discover example.com | python -m scraper --crawl -   # discover, then crawl
python -m scraper https://example.com/old-page --wayback             # archived copy if every tier fails
```

[`docs/1-getting-started/overview.md`](docs/1-getting-started/overview.md) explains every part in more depth.

## Options and settings

<details>
<summary><b>Command-line flags</b></summary>

| Flag | What it does |
|---|---|
| `--format markdown\|json` | Markdown (default) or the full result with `meta.trace` |
| `--css "name=selector,…"` | Pull fields with CSS selectors; free; needs a page from tiers 0–2 |
| `--extract "field,field"` | Let the tier 3 agent fill named fields; paid |
| `--crawl FILE` | Scrape a list of URLs (one per line; `-` reads stdin) |
| `--out DIR` / `--resume` | With `--crawl`: one `.md` per page plus `results.jsonl`; skip finished URLs on a rerun |
| `--concurrency N` / `--rate SECONDS` | With `--crawl`: pages at once (default 4); gap per site (default 1 s) |
| `--no-robots` | With `--crawl`: ignore robots.txt (only for your own sites) |
| `--discover SITE` / `--limit N` | Print a site's page URLs from sitemaps and feeds (default limit 1000) |
| `--wayback` | Use the Internet Archive's copy when every tier fails |

</details>

<details>
<summary><b>Settings</b> (environment variables or a <code>.env</code> file; template: <a href=".env.example"><code>.env.example</code></a>)</summary>

| Setting | Default | What it does |
|---|---|---|
| `SCRAPER_ENABLE_HTTP` / `_STEALTH` / `_BROWSER` | `true` | Turn tiers 0, 1, 2 on or off |
| `SCRAPER_ENABLE_AGENT`, `SCRAPER_BROWSER_USE_API_KEY` | off | Tier 3 (Browser Use, paid) |
| `SCRAPER_ENABLE_API`, `SCRAPER_FIRECRAWL_API_KEY` | off | Tier 4 (Firecrawl; keyless free tier without a key) |
| `SCRAPER_MAX_SPEND_USD` | `2.0` | Paid spend cap per run or crawl; each tier 3 attempt counts $0.50 |
| `SCRAPER_PROXIES` | empty | Proxies, comma-separated, `http://user:pass@host:port#cc` (`#cc` = country, e.g. `#us`) |
| `SCRAPER_PINS` | empty | Start chosen sites at a fixed tier, e.g. `reddit.com=1` |
| `SCRAPER_PROFILE_DIR` | `storage/profiles` | Saved browser profile per site; empty = fresh each time |
| `SCRAPER_CAPTURE_XHR` | `false` | Keep the JSON a page loads in `meta.xhr` |
| `SCRAPER_WAYBACK` | `false` | `--wayback` for every run |
| `SCRAPER_RATE_LIMIT_RETRIES` / `_WAIT_S` | `2` / `5.0` | Waits on a rate limit before moving on; first wait in seconds |
| `SCRAPER_RETRY_ATTEMPTS` | `3` | Tries per tier on network errors |
| `SCRAPER_REPROBE_RATE` | `0.05` | Share of visits that re-test the cheapest tier |
| `SCRAPER_CRAWL_CONCURRENCY` / `_RATE_S` | `4` / `1.0` | Crawl defaults |
| `SCRAPER_RESPECT_CRAWL_DELAY` | `true` | Honour robots.txt Crawl-delay |
| `SCRAPER_AGENT_PROFILE_ID`, `_PROXY_COUNTRY`, `_WORKSPACE_ID`, `_CACHE_SCRIPT` | unset | Tier 3 extras: logged-in profile, proxy country, script caching |

</details>

**About proxies.** Free proxy lists (for example Webshare's 10 free proxies) spread the load, but they are datacenter IPs that Cloudflare often flags. In testing, they failed challenges that passed from a home IP. When that happens, tier 1 retries once from your own IP and records `meta.proxy = "skipped after challenge"`. If your IP must stay hidden, leave `SCRAPER_PROXIES` empty. For sites that block by IP reputation, tier 3 brings residential proxies.

## Benchmark

`python -m scraper.bench` runs 12 real pages from [`bench/targets.csv`](bench/targets.csv) one at a time, starting each at tier 0. A page passes only if the result contains the text the target expects. Latest run, free tiers only (2026-12-02):

| Category | Pages | Success | Tier that won | Median time |
|---|---|---|---|---|
| Static HTML | 3 | 100% | tier 0 | 3 s |
| JavaScript-rendered | 2 | 100% | tier 1 | 24 s |
| Lazy loading | 2 | 100% | tier 0 and 1 | 13 s |
| PDF | 1 | 100% | tier 0 | 4 s |
| Big sites (Reddit, Medium) | 2 | 100% | tier 1 | 55 s |
| Cloudflare challenge | 1 | 100% | tier 1 | 225 s |
| Antibot challenge | 1 | 100% | tier 1 | 169 s |

The two challenge pages are slow because the attempt through the free proxy fails first; tier 1 then solves the challenge from the home IP. All runs: [`bench/results/`](bench/results/).

## Progress

```mermaid
timeline
    title From v1.0 to v3.0
    2026-07-08 : v1.0 · the escalation ladder, four tiers
    2026-07-09 : v2.0 · crawl mode with robots.txt and rate limits
               : v2.1 · retries, resumable crawls
    2026-11-16 : Cloudflare research, ten sources
               : v2.2 · tier 0 and the challenge solver
    2026-12-02 : v3.0 · verdicts, sticky proxies, browser profiles, Chrome tier, discovery, benchmark
```

Each version has a git tag and its own design folder in [`docs/2-versions/`](docs/2-versions/). [`CHANGELOG.md`](CHANGELOG.md) lists what changed in each. Not built yet: robots.txt checks for single URLs, and detection of decoy pages (Cloudflare's AI Labyrinth).

## Project structure

```mermaid
flowchart LR
    subgraph entry["Entry points"]
        CLI["cli.py<br/>python -m scraper"]
        CRAWL["crawl.py<br/>--crawl"]
        BENCH["bench.py<br/>python -m scraper.bench"]
    end
    subgraph core["Core"]
        ORCH["orchestrator.py<br/>runs the ladder"]
        GATE["gate.py + detect.py<br/>verdicts"]
        MEM["memory.py<br/>tier per site"]
        PARSE["parse.py<br/>Markdown, embedded data, CSS"]
    end
    subgraph tiers["tiers/"]
        T["tier0_http · tier1_stealth · tier2_browser<br/>tier3_agent · tier4_api"]
    end
    subgraph ops["ops/"]
        PX["proxies.py<br/>sticky proxy + locale"]
        POL["robots.py · ratelimit.py · retry.py"]
        DISC["discover.py<br/>sitemaps, feeds, wayback"]
    end
    CLI --> ORCH
    CRAWL --> ORCH
    BENCH --> ORCH
    CLI --> DISC
    CRAWL --> POL
    ORCH --> T
    ORCH --> MEM
    ORCH -.->|--wayback| DISC
    T --> GATE
    T --> PARSE
    T --> PX
```

```
escalation-scraper/
├── scraper/              the code (about 1,700 lines of Python)
│   ├── tiers/            one file per tier
│   └── ops/              proxies, robots.txt, rate limits, retries, discovery
├── skills/               escalation-scraper: the portable Agent Skill version
├── tests/                262 offline tests; fixtures/ holds real saved pages
├── bench/                benchmark targets and results
├── docs/
│   ├── 1-getting-started/      overview, install, Docker, sharing, full changelog
│   ├── 2-versions/             one folder per version: design and build plan
│   ├── 3-cloudflare-research/  ten sources on scraping Cloudflare sites, summarised
│   └── 4-teaching-tools/       offline course and visual map (open the .html files)
├── AGENTS.md             setup and rules for AI coding assistants
├── CHANGELOG.md          versions at a glance
├── Dockerfile, docker-compose.yml
└── pyproject.toml
```

## Learn the subject

- [`docs/1-getting-started/overview.md`](docs/1-getting-started/overview.md): how the scraper works, its history and known limits.
- [`docs/3-cloudflare-research/`](docs/3-cloudflare-research/): ten sources on scraping Cloudflare-protected sites, summarised and compared with this tool.
- [`docs/4-teaching-tools/cloudflare-scraping-course.html`](docs/4-teaching-tools/cloudflare-scraping-course.html): a ten-lesson offline course with a request simulator, an error-code decoder and a quiz. Download it and open it in a browser.

## Responsible use

The scraper fetches public pages the way a careful visitor would, and goes no further.

- **It does:** match a real browser's fingerprint, solve the challenges a normal visitor sees, honour robots.txt and Crawl-delay in crawl mode, rate-limit per site, keep paid tiers off by default and capped.
- **It does not:** call a site's origin server to skip Cloudflare, reverse-engineer Cloudflare's challenge scripts, pose as Googlebot or other verified bots, get past logins or paywalls without an account, or send denial-of-service volumes.
- **Your part:** check each site's terms of service, and whether the data you collect is personal data. robots.txt is not checked for single URLs. For your own Cloudflare sites, add an allow rule for your crawler instead.

## Contributing

Issues and pull requests are welcome; see [`CONTRIBUTING.md`](CONTRIBUTING.md). The most useful contributions are real block pages for the test fixtures and new benchmark targets.

## License

[MIT](LICENSE)
