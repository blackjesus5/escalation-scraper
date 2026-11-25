# Install guide

These are the terminal commands to set up the escalation-ladder scraper and the optional tools from the Cloudflare research, on macOS. A Linux note is at the end.

Everything in sections 1–4 is **free, open-source software**. Section 5 installs client libraries for **paid services**: the software is free, but the services charge you. Section 6 lists optional extra tools from the research.

| What | Cost | Needed for |
|---|---|---|
| Python, curl_cffi, Scrapling, Patchright, Playwright, Crawlee | Free | Tiers 0, 1, 2 |
| Chromium browser (downloaded by Playwright) | Free | Tiers 1, 2 |
| Google Chrome | Free | Optional: `real_chrome` engine (v3 design) |
| browser-use-sdk, firecrawl-py | Free libraries, **paid services** | Tiers 3, 4 |
| Residential or mobile proxies | **Paid**, per GB | Only if your own IP gets blocked |

---

## 1. Prerequisites

```bash
# Apple command-line tools (compiler, git). Skip if already installed.
xcode-select --install

# Homebrew (package manager). Skip if `brew --version` already works.
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"

# Python 3.11 or newer (the project needs >=3.11)
brew install python@3.11

# Optional but handy: uv, a fast Python package and tool installer
brew install uv

# Check
python3.11 --version
git --version
```

## 2. Project folder and virtual environment

The project has no remote repository; it lives in `escalation-scraper`.

```bash
cd escalation-scraper

# Create an isolated Python environment for this project (once)
python3.11 -m venv .venv

# Activate it (every new terminal session)
source .venv/bin/activate

# Up-to-date installer tools
python -m pip install --upgrade pip setuptools wheel
```

## 3. Free tiers: 0, 1 and 2

```bash
# Scraper + its free dependencies:
#   scrapling[fetchers]  -> tier 0 (curl_cffi) and tier 1 (Patchright stealth Chromium)
#   markitdown[pdf]      -> HTML/PDF/DOCX to Markdown
#   crawlee[playwright]  -> tier 2
#   pytest               -> tests
pip install -e ".[browser,dev]"

# Browsers and system dependencies for Scrapling's fetchers
scrapling install

# Chromium for Playwright / Crawlee (tier 2)
python -m playwright install chromium

# Only if tier 1 later reports a missing browser for Patchright:
python -m patchright install chromium
```

What gets installed (versions as of 2026-11-16): `curl_cffi` 0.15.0, `scrapling` 0.4.10, `patchright` 1.61.1, `playwright` 1.61.0, `crawlee` 1.8.1.

## 4. Optional: real Google Chrome

Needed only for the planned v3 change that makes tier 2 a real installed Chrome (`real_chrome=True`).

```bash
brew install --cask google-chrome
```

## 5. Optional: paid tiers 3 and 4

```bash
# Client libraries for Browser Use Cloud (tier 3) and Firecrawl (tier 4)
pip install -e ".[browser,agent,api]"
```

Then configure them in `.env`. The file is git-ignored; never commit keys.

```bash
cat > .env <<'EOF'
# Tier 3: Browser Use Cloud agent (paid per run, capped at $0.50 a run in code)
SCRAPER_ENABLE_AGENT=false
SCRAPER_BROWSER_USE_API_KEY=

# Tier 4: Firecrawl (works keyless on a rate-limited free tier; a key unlocks more)
SCRAPER_ENABLE_API=false
SCRAPER_FIRECRAWL_API_KEY=

# Paid spend cap per run or crawl in USD (each tier 3 attempt counts $0.50)
SCRAPER_MAX_SPEND_USD=2.0

# Optional proxies for tiers 0 and 1, comma-separated http://user:pass@host:port#cc
# (#cc = proxy country, e.g. #us; sets browser language and timezone)
SCRAPER_PROXIES=

# Set to false to skip tier 0 (plain HTTP) on JavaScript-heavy sites
SCRAPER_ENABLE_HTTP=true

# Start these sites at tier 1 (full JS content), e.g. reddit.com=1,uxdesign.cc=1
SCRAPER_PINS=

# On 429 / Cloudflare 1015: waits before escalating, and the first wait in seconds
SCRAPER_RATE_LIMIT_RETRIES=2
SCRAPER_RATE_LIMIT_WAIT_S=5
EOF
```

**Warning:** `cat > .env` **overwrites** an existing `.env`. Your current `.env` already holds a Browser Use key. To keep it, edit the file instead of running this command, or back it up first with `cp .env .env.backup`. Set `SCRAPER_ENABLE_AGENT` / `SCRAPER_ENABLE_API` to `true` only when you accept the cost.

## 6. Optional extra tools from the research

None of these are needed by the scraper. They are the alternatives the summaries compare against.

```bash
# crawl4ai: crawler CLI (`crwl`), used to fetch the Medium and Reddit pages during the research.
# Installed as a standalone tool, outside the project's venv.
uv tool install crawl4ai
crawl4ai-setup

# Camoufox: patched Firefox, highest open-source success in ZenRows' tests, slow
pip install -U "camoufox[geoip]"
python -m camoufox fetch

# SeleniumBase UC mode: patched Selenium; its Turnstile click needs a visible window
pip install seleniumbase

# FlareSolverr: self-hosted challenge-solving proxy (needs Docker)
brew install --cask docker          # then start Docker Desktop once
docker run -d --name flaresolverr -p 8191:8191 ghcr.io/flaresolverr/flaresolverr:latest
```

## 7. Check that it works

```bash
cd escalation-scraper
source .venv/bin/activate

# Unit tests (offline, about 4 seconds)
python -m pytest -q

# Tier 0: plain page, should report tier 0 in about 2 s
SCRAPER_ENABLE_AGENT=false SCRAPER_ENABLE_API=false \
  python -m scraper https://example.com --format json | python -c "import sys,json;d=json.load(sys.stdin);print('tier',d['tier'],'status',d['status'])"

# Tier 1 + Cloudflare solver: a public Cloudflare practice page, should report tier 1
SCRAPER_ENABLE_AGENT=false SCRAPER_ENABLE_API=false \
  python -m scraper https://www.scrapingcourse.com/cloudflare-challenge --format json | python -c "import sys,json;d=json.load(sys.stdin);print('tier',d['tier'],'status',d['status'])"
```

The `SCRAPER_ENABLE_AGENT=false SCRAPER_ENABLE_API=false` prefix keeps a test run on the free tiers even if `.env` enables the paid ones.

## 8. Maintenance

```bash
source .venv/bin/activate

# Update the scraping libraries (Cloudflare changes often; solver fixes ship here)
pip install -U "scrapling[fetchers]" curl_cffi
scrapling install --force

# Rebuild the environment from scratch if something is badly broken
deactivate
rm -rf .venv
python3.11 -m venv .venv && source .venv/bin/activate
pip install -e ".[browser,dev]" && scrapling install && python -m playwright install chromium
```

After a library update, run section 7 again. A failing Cloudflare check usually means the solver needs a newer Scrapling.

## Linux note

The same commands work with these changes:

```bash
sudo apt install -y python3.11 python3.11-venv git         # instead of brew
python -m playwright install-deps chromium                  # system libraries for the browser
```
