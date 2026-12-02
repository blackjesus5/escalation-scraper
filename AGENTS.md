# AGENTS.md

Instructions for AI coding assistants (Claude Code, Codex, Cursor, Copilot, Gemini and others) working in this repository. People: start with [README.md](README.md).

## What this project is

`escalation-scraper` turns a URL into clean Markdown or JSON. It tries the cheapest fetch first (plain HTTP with Chrome's TLS fingerprint) and moves to a stealth browser, the installed Google Chrome, or paid services only when a site refuses. Python 3.11+, package `scraper/`, command `python -m scraper`.

## Set it up

Run these from the repository root. Each step should succeed before the next.

```bash
python3 --version                      # must be 3.11 or newer
python3 -m venv .venv
source .venv/bin/activate              # Windows: .venv\Scripts\activate
pip install -e ".[browser,dev]"
scrapling install                      # downloads the stealth browser for tier 1 (a few hundred MB)
python -m pytest -q                    # expect: all tests pass, offline, in about 5 seconds
python -m scraper https://example.com  # expect: Markdown mentioning "documentation examples"
```

Optional: Google Chrome installed enables tier 2. No API keys are needed; tiers 3 and 4 are paid and off by default.

If `scrapling install` or a browser download fails, the free HTTP tier still works: `SCRAPER_ENABLE_STEALTH=false SCRAPER_ENABLE_BROWSER=false python -m scraper https://example.com`.

## Use it

```bash
python -m scraper URL                              # Markdown to stdout
python -m scraper URL --format json                # result + meta.trace (which tier, why)
python -m scraper --crawl urls.txt --out results/  # many URLs, one .md each + results.jsonl
python -m scraper --discover example.com           # list a site's pages from sitemaps/feeds
python -m scraper URL --css "title=h1,price=.price" # pull fields with CSS selectors
```

Every option and setting: [README.md](README.md#options-and-settings). Settings are `SCRAPER_*` environment variables or a `.env` file (template: `.env.example`).

## Work on it

- Tests run offline: every tier takes an injectable fake fetcher. Write the test first, then the code. Run `python -m pytest -q` before every commit.
- Live checks against real sites: `python -m scraper.bench` (about 10 minutes, 12 pages).
- Map of the code: `scraper/orchestrator.py` runs the ladder; `scraper/gate.py` decides what each response means; `scraper/tiers/` has one file per tier; `scraper/ops/` has crawl helpers, proxies and discovery.
- Check library APIs against the installed versions before using them (Scrapling, curl_cffi and Browser Use change often).
- Keep changes small, on a branch, with a commit message that says why.

## Rules

- Never commit `.env`, `.scraper_memory.json` or `storage/` (keys, proxy logins, cookies). They are in `.gitignore`.
- Don't add ways around access control: no calling a site's origin IP to skip Cloudflare, no reverse-engineering challenge scripts, no posing as Googlebot, no getting past logins or paywalls without an account.
- Keep crawl mode polite by default: robots.txt on, per-domain rate limiting on.
- Paid tiers stay off by default and capped (`SCRAPER_MAX_SPEND_USD`).
