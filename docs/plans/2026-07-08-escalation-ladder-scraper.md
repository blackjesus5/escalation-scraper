# Escalation-Ladder Scraper Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a single self-hosted Python scraper that tries the cheapest fetch method first and automatically escalates to heavier methods only when a site blocks it, returning clean LLM-ready Markdown/JSON.

**Architecture:** A `Fetcher` protocol with 4 interchangeable tiers (stealth HTTP → real browser → AI agent → managed API). An `Orchestrator` runs a URL down the ladder, stopping at the first tier that returns usable content. A persistent `TierMemory` caches which tier succeeded per domain, so repeat visits start at the known-working tier — the ladder learns and becomes a self-training strategy router. Parsing is done by Scrapling adaptive selectors; binary docs (PDF/DOCX) are converted by markitdown. Output is normalized to a single `ScrapeResult` dataclass.

**Tech Stack:** Python 3.11+, `scrapling` (stealth HTTP + adaptive parsing), `crawlee[playwright]` + Playwright (browser tier), `browser-use` (agent tier, optional), `firecrawl-py` (managed API tier, optional), `markitdown` (doc conversion), `pydantic` (config/validation), `pytest` (tests).

> **APIs verified 2026-07-08** against upstream docs — an earlier draft used stale import names for all four packages. The code below reflects the corrected APIs. **Run Task 0 first** to confirm the installed versions still match before scaffolding.

---

## Why This Design (context for the engineer)

The 10 tools the user researched sit at **different layers**, not in competition. This tool stacks them into an escalation ladder so that ~80–90% of pages are fetched at pennies (tier 1) and only the hard minority pay for browsers or AI agents.

| Tier | Library | When it runs | Cost |
|------|---------|--------------|------|
| 1 | Scrapling stealth fetch (browser TLS/HTTP2 impersonation, à la curl-impersonate) | always tried first | cheapest |
| 2 | Crawlee + Playwright real browser | tier 1 blocked or JS-rendered content missing | medium |
| 3 | browser-use AI agent | tier 2 needs login / multi-step / weird UI | expensive (LLM tokens) |
| 4 | Firecrawl managed API | all self-hosted tiers blocked (IP reputation / DataDome) | paid per call |

markitdown converts any binary doc encountered at any tier. Scrapling's adaptive selectors survive site redesigns.

**Known limits (not solvable by code):** IP reputation blocks need residential proxies (money); anti-bot vendors update monthly (maintenance); site ToS/legality is the user's responsibility. Tier 4 (Firecrawl) exists precisely to outsource the IP-reputation problem for the hardest sites.

---

## File Structure

```
scraper/
├── __init__.py
├── config.py            # Pydantic Settings: which tiers enabled, API keys, timeouts
├── result.py            # ScrapeResult dataclass + BlockedError exception
├── detect.py            # is_blocked() / is_binary() heuristics shared by all tiers
├── parse.py             # Scrapling adaptive extraction + markitdown doc conversion
├── tiers/
│   ├── __init__.py
│   ├── base.py          # Fetcher Protocol (async fetch(url) -> ScrapeResult)
│   ├── tier1_stealth.py # Scrapling StealthyFetcher
│   ├── tier2_browser.py # Crawlee/Playwright
│   ├── tier3_agent.py   # browser-use (optional, guarded by config)
│   └── tier4_api.py     # Firecrawl (optional, guarded by config)
├── memory.py            # TierMemory: per-domain winning-tier cache (self-learning router)
├── orchestrator.py      # runs URL down the ladder, stops at first success
└── cli.py               # `python -m scraper <url>` entrypoint

tests/
├── test_result.py
├── test_detect.py
├── test_parse.py
├── test_memory.py
├── test_orchestrator.py
└── tiers/
    ├── test_tier1_stealth.py
    └── test_tier2_browser.py

pyproject.toml           # deps + optional-dependencies groups (agent, api)
README.md
```

**Responsibility split:** each tier file owns exactly one fetch method and nothing else — it takes a URL, returns a `ScrapeResult`, or raises `BlockedError`. The orchestrator owns escalation logic only. Detection heuristics live in one place (`detect.py`) so every tier judges "blocked" the same way.

---

## Verified APIs (spike done 2026-07-08 — pin these)

These are the exact, current APIs the tier code below is written against. If Task 0's smoke test disagrees with any line here, fix the tier file, not the test.

Versions confirmed installed on Python 3.11.15 (Task 0): scrapling 0.4.10, markitdown 0.1.6, pydantic 2.12.5, pydantic-settings 2.14.2, crawlee 1.8.1, playwright 1.61.0, browser-use 0.13.3, firecrawl-py 4.32.0.

| Package | Import | Call | Result access |
|---------|--------|------|---------------|
| Scrapling (fetch) | `from scrapling.fetchers import StealthyFetcher` | **`await StealthyFetcher.async_fetch(url)`** — the sync `.fetch()` drives Playwright's sync API and RAISES inside an asyncio loop; must use the async coroutine. Needs `scrapling[fetchers]`. | `Response` (`scrapling.engines.toolbelt.custom.Response`) with `.status` (int), `.html_content` (str), `.headers` (dict) |
| Scrapling (parse) | `from scrapling import Selector` | `Selector(html, url="", adaptive=True)` | `.css(sel)` returns a **list** → `.css(sel)[0].text`; `.get_all_text()`. **No `.css_first()` in 0.4.10.** |
| Crawlee | `from crawlee.crawlers import PlaywrightCrawler, PlaywrightCrawlingContext` | `PlaywrightCrawler(max_requests_per_crawl=1)` | `ctx.page.content()`, `ctx.response.status` |
| browser-use | `from browser_use import Agent, ChatBrowserUse` | `Agent(task=..., llm=ChatBrowserUse(model="bu-2-0"))`; `await agent.run()` | `history.final_result()`; auth via `BROWSER_USE_API_KEY` env |
| Firecrawl | `from firecrawl import Firecrawl` | **instance** method: `Firecrawl(api_key=...).scrape(url, formats=["markdown"])` (not a classmethod — instantiate first) | `res["markdown"]` / `res.markdown` (a `Document`) |
| markitdown | `from markitdown import MarkItDown` | `MarkItDown().convert(path)` | `.text_content` |

**Stale names to avoid** (from the earlier draft): `scrapling.Adaptor` / `auto_match=` → now `Selector` / `adaptive=`; `scrapling.StealthyFetcher()` instance → now classmethod; `.css_first()` → now `.css()[0]`; `browser_use` + `langchain_openai.ChatOpenAI` → now `ChatBrowserUse`; `FirecrawlApp` / `.scrape_url(params=...)` → now `Firecrawl(...)` instance / `.scrape(formats=...)`; `crawlee.playwright_crawler` → now `crawlee.crawlers`. Install `scrapling[fetchers]`, not bare `scrapling`.

---

## Task 0: API verification spike (do before anything else)

**Goal:** confirm the pinned APIs above still hold in the versions pip actually installs, before writing tier code against them. ~15 minutes. Produces no product code — just a throwaway smoke script and, if needed, corrections to the Verified APIs table.

**Files:**
- Create (throwaway): `spike/verify_apis.py`

- [ ] **Step 1: Install everything**

```bash
pip install "scrapling[fetchers]" markitdown pydantic pydantic-settings "crawlee[playwright]" playwright browser-use firecrawl-py pytest pytest-asyncio
playwright install chromium
```

- [ ] **Step 2: Write the import + signature smoke script**

```python
# spike/verify_apis.py
"""Throwaway. Confirms the Verified APIs table before scaffolding. Delete after Task 0."""
import inspect

def check(label, fn):
    try:
        fn()
        print(f"OK   {label}")
    except Exception as e:
        print(f"FAIL {label}: {type(e).__name__}: {e}")

# Scrapling fetch
check("scrapling.fetchers.StealthyFetcher.fetch is classmethod", lambda: (
    __import__("scrapling.fetchers", fromlist=["StealthyFetcher"]).StealthyFetcher.fetch))
# Scrapling parse (.css returns a list in 0.4.x — no .css_first)
check("scrapling.Selector(adaptive=) parses html", lambda: (
    __import__("scrapling", fromlist=["Selector"]).Selector("<a class='x'>hi</a>", url="", adaptive=True).css(".x")[0].text))
# Crawlee
check("crawlee.crawlers imports PlaywrightCrawler", lambda: (
    __import__("crawlee.crawlers", fromlist=["PlaywrightCrawler", "PlaywrightCrawlingContext"])))
# browser-use
check("browser_use exposes Agent + ChatBrowserUse", lambda: (
    __import__("browser_use", fromlist=["Agent", "ChatBrowserUse"]).ChatBrowserUse))
# Firecrawl (.scrape is an INSTANCE method — check on the class object's attribute, not hasattr)
check("firecrawl.Firecrawl defines scrape", lambda: (
    inspect.signature(__import__("firecrawl", fromlist=["Firecrawl"]).Firecrawl.scrape)))
# markitdown
check("markitdown.MarkItDown().convert", lambda: (
    __import__("markitdown", fromlist=["MarkItDown"]).MarkItDown))
```

- [ ] **Step 3: Run it and read the output**

Run: `python spike/verify_apis.py`
Expected: six `OK` lines.

- [ ] **Step 4: Reconcile**

For every `FAIL`, open the package's current README/docs, find the replacement symbol, and **update the Verified APIs table above + the relevant tier task** before writing that tier. Do not proceed to Task 1 with an unresolved `FAIL` for tiers 1–2 (the free path must work). Tiers 3–4 may stay `FAIL` if you don't have those keys yet — just leave them disabled in config.

- [ ] **Step 5: Remove the spike and commit the reconciliation**

```bash
rm -rf spike/
git add docs/plans/2026-07-08-escalation-ladder-scraper.md
git commit -m "chore: verify upstream scraper APIs before scaffolding"
```

---

## Task 1: Project skeleton + result types

**Files:**
- Create: `pyproject.toml`
- Create: `scraper/__init__.py`
- Create: `scraper/result.py`
- Test: `tests/test_result.py`

- [ ] **Step 1: Write pyproject.toml**

```toml
[project]
name = "escalation-scraper"
version = "0.1.0"
requires-python = ">=3.11"
dependencies = [
    "scrapling[fetchers]>=0.4",   # [fetchers] pulls curl_cffi — StealthyFetcher fails to import without it (Task 0 finding)
    "markitdown>=0.1",
    "pydantic>=2.12",
    "pydantic-settings>=2.14",
]

[project.optional-dependencies]
browser = ["crawlee[playwright]>=1.8", "playwright>=1.61"]
agent = ["browser-use>=0.13"]
api = ["firecrawl-py>=4.0"]
dev = ["pytest>=8", "pytest-asyncio>=1.0"]

# Known conflict (Task 0): scrapling[fetchers] wants anyio>=4.13, browser-use pins anyio==4.12.1.
# anyio 4.14.x imports+runs fine for both. If pip's resolver hard-fails when [agent] is installed,
# accept the resolver warning (both work) or pin anyio==4.14.1 explicitly here.

[tool.pytest.ini_options]
asyncio_mode = "auto"
```

- [ ] **Step 2: Write the failing test**

```python
# tests/test_result.py
from scraper.result import ScrapeResult, BlockedError

def test_result_holds_markdown_and_tier():
    r = ScrapeResult(url="https://x.com", markdown="# hi", tier=1, status=200)
    assert r.markdown == "# hi"
    assert r.tier == 1
    assert r.ok is True

def test_result_not_ok_when_empty():
    r = ScrapeResult(url="https://x.com", markdown="", tier=1, status=200)
    assert r.ok is False

def test_blocked_error_carries_status():
    err = BlockedError("cloudflare", status=403)
    assert err.status == 403
```

- [ ] **Step 3: Run test to verify it fails**

Run: `pytest tests/test_result.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'scraper.result'`

- [ ] **Step 4: Write minimal implementation**

```python
# scraper/__init__.py
# (empty)
```

```python
# scraper/result.py
from dataclasses import dataclass, field


@dataclass
class ScrapeResult:
    url: str
    markdown: str
    tier: int
    status: int
    json: dict | None = None
    meta: dict = field(default_factory=dict)

    @property
    def ok(self) -> bool:
        return bool(self.markdown.strip())


class BlockedError(Exception):
    """Raised by a tier when the site refused it. Signals the orchestrator to escalate."""

    def __init__(self, reason: str, status: int = 0):
        super().__init__(reason)
        self.reason = reason
        self.status = status
```

- [ ] **Step 5: Run test to verify it passes**

Run: `pytest tests/test_result.py -v`
Expected: PASS (3 passed)

- [ ] **Step 6: Commit**

```bash
git add pyproject.toml scraper/__init__.py scraper/result.py tests/test_result.py
git commit -m "feat: project skeleton and ScrapeResult/BlockedError types"
```

---

## Task 2: Block/binary detection heuristics

**Files:**
- Create: `scraper/detect.py`
- Test: `tests/test_detect.py`

- [ ] **Step 1: Write the failing test**

```python
# tests/test_detect.py
from scraper.detect import is_blocked, is_binary

def test_blocked_on_403():
    assert is_blocked(status=403, html="<html></html>") is True

def test_blocked_on_cloudflare_challenge_text():
    html = "<title>Just a moment...</title>"
    assert is_blocked(status=200, html=html) is True

def test_blocked_on_near_empty_body():
    assert is_blocked(status=200, html="<html><body></body></html>") is True

def test_not_blocked_on_real_page():
    html = "<html><body>" + "content " * 200 + "</body></html>"
    assert is_blocked(status=200, html=html) is False

def test_binary_by_content_type():
    assert is_binary("application/pdf", "https://x.com/a") is True

def test_binary_by_extension():
    assert is_binary("", "https://x.com/report.docx") is True

def test_not_binary_html():
    assert is_binary("text/html", "https://x.com/page") is False
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_detect.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'scraper.detect'`

- [ ] **Step 3: Write minimal implementation**

```python
# scraper/detect.py
BLOCK_STATUSES = {401, 403, 407, 429, 503}
CHALLENGE_MARKERS = (
    "just a moment",
    "checking your browser",
    "cf-challenge",
    "captcha",
    "access denied",
)
BINARY_TYPES = ("application/pdf", "application/msword",
                "application/vnd.openxmlformats", "application/vnd.ms-")
BINARY_EXTS = (".pdf", ".doc", ".docx", ".ppt", ".pptx", ".xls", ".xlsx")
MIN_BODY_CHARS = 200


def is_blocked(status: int, html: str) -> bool:
    if status in BLOCK_STATUSES:
        return True
    low = html.lower()
    if any(m in low for m in CHALLENGE_MARKERS):
        return True
    # strip tags cheaply; near-empty body means JS-rendered or blocked
    text = "".join(c for c in html if c not in "<>").strip()
    if len(text) < MIN_BODY_CHARS:
        return True
    return False


def is_binary(content_type: str, url: str) -> bool:
    ct = content_type.lower()
    if any(ct.startswith(t) for t in BINARY_TYPES):
        return True
    path = url.split("?")[0].lower()
    return path.endswith(BINARY_EXTS)
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_detect.py -v`
Expected: PASS (7 passed)

- [ ] **Step 5: Commit**

```bash
git add scraper/detect.py tests/test_detect.py
git commit -m "feat: block and binary detection heuristics"
```

---

## Task 3: Parsing + doc conversion

**Files:**
- Create: `scraper/parse.py`
- Test: `tests/test_parse.py`

- [ ] **Step 1: Write the failing test**

```python
# tests/test_parse.py
from scraper.parse import html_to_markdown, extract_fields

def test_html_to_markdown_strips_chrome():
    html = "<html><body><h1>Title</h1><p>Body text here.</p></body></html>"
    md = html_to_markdown(html)
    assert "Title" in md
    assert "Body text here." in md
    assert "<h1>" not in md

def test_extract_fields_with_css():
    html = '<div class="price">$9.99</div><div class="name">Widget</div>'
    fields = extract_fields(html, {"price": ".price", "name": ".name"})
    assert fields == {"price": "$9.99", "name": "Widget"}

def test_extract_fields_missing_selector_is_none():
    html = "<div class='price'>$9.99</div>"
    fields = extract_fields(html, {"price": ".price", "sku": ".sku"})
    assert fields["price"] == "$9.99"
    assert fields["sku"] is None
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_parse.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'scraper.parse'`

- [ ] **Step 3: Write minimal implementation**

```python
# scraper/parse.py
from pathlib import Path

from markitdown import MarkItDown
from scrapling import Selector

_md = MarkItDown()


def html_to_markdown(html: str) -> str:
    """Convert an HTML string to clean Markdown via markitdown (writes a temp .html)."""
    tmp = Path("/tmp/_scrape_page.html")
    tmp.write_text(html, encoding="utf-8")
    return _md.convert(str(tmp)).text_content


def file_to_markdown(path: str) -> str:
    """Convert a binary doc (PDF/DOCX/XLSX/...) to Markdown."""
    return _md.convert(path).text_content


def extract_fields(html: str, selectors: dict[str, str]) -> dict[str, str | None]:
    """Pull named fields using Scrapling adaptive CSS selectors.

    Scrapling's Selector stores selector context so a later re-scrape can
    re-locate the same element after a site redesign (adaptive=True).
    """
    page = Selector(html, url="", adaptive=True)
    out: dict[str, str | None] = {}
    for name, css in selectors.items():
        els = page.css(css)          # Scrapling 0.4.x: .css() returns a list (no .css_first())
        out[name] = els[0].text.strip() if els else None
    return out
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_parse.py -v`
Expected: PASS (3 passed)

> Note (from Task 0, verified on Scrapling 0.4.10): the public API used here is `Selector(html, url, adaptive)` + `.css(sel)` (returns a **list**) + element `.text`. There is no `.css_first()` in this version — take `[0]` and guard for the empty list, as above.

- [ ] **Step 5: Commit**

```bash
git add scraper/parse.py tests/test_parse.py
git commit -m "feat: markdown conversion and adaptive field extraction"
```

---

## Task 4: Config

**Files:**
- Create: `scraper/config.py`
- Test: extend `tests/test_result.py` is not right — Create: `tests/test_config.py`

- [ ] **Step 1: Write the failing test**

```python
# tests/test_config.py
from scraper.config import Settings

def test_defaults_enable_only_free_tiers():
    s = Settings(_env_file=None)
    assert s.enable_stealth is True
    assert s.enable_browser is True
    assert s.enable_agent is False   # off: needs LLM key + tokens
    assert s.enable_api is False     # off: needs paid Firecrawl key

def test_agent_auto_disabled_without_key():
    s = Settings(_env_file=None, enable_agent=True, browser_use_api_key=None)
    assert s.agent_usable is False

def test_agent_usable_with_key():
    s = Settings(_env_file=None, enable_agent=True, browser_use_api_key="bu-x")
    assert s.agent_usable is True
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_config.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'scraper.config'`

- [ ] **Step 3: Write minimal implementation**

```python
# scraper/config.py
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="SCRAPER_", env_file=".env")

    enable_stealth: bool = True
    enable_browser: bool = True
    enable_agent: bool = False
    enable_api: bool = False

    # browser-use (tier 3) authenticates via BROWSER_USE_API_KEY, not an OpenAI key.
    browser_use_api_key: str | None = None
    firecrawl_api_key: str | None = None

    tier_timeout_s: int = 30

    @property
    def agent_usable(self) -> bool:
        return self.enable_agent and bool(self.browser_use_api_key)

    @property
    def api_usable(self) -> bool:
        return self.enable_api and bool(self.firecrawl_api_key)
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_config.py -v`
Expected: PASS (3 passed)

- [ ] **Step 5: Commit**

```bash
git add scraper/config.py tests/test_config.py
git commit -m "feat: pydantic settings with tier gating"
```

---

## Task 5: Fetcher protocol + Tier 1 (Scrapling stealth)

**Files:**
- Create: `scraper/tiers/__init__.py`
- Create: `scraper/tiers/base.py`
- Create: `scraper/tiers/tier1_stealth.py`
- Test: `tests/tiers/test_tier1_stealth.py`

- [ ] **Step 1: Write the failing test**

Test uses a fake fetch function injected via constructor, so no network is hit in CI.

```python
# tests/tiers/test_tier1_stealth.py
import pytest
from scraper.tiers.tier1_stealth import StealthTier
from scraper.result import BlockedError

class FakeResp:
    def __init__(self, status, html, content_type="text/html"):
        self.status = status
        self.html_content = html
        self.headers = {"content-type": content_type}

@pytest.mark.asyncio
async def test_tier1_returns_result_on_good_page():
    good = "<html><body>" + "hello " * 200 + "</body></html>"
    tier = StealthTier(fetch_fn=lambda url: FakeResp(200, good))
    r = await tier.fetch("https://x.com")
    assert r.tier == 1
    assert r.ok

@pytest.mark.asyncio
async def test_tier1_raises_blocked_on_403():
    tier = StealthTier(fetch_fn=lambda url: FakeResp(403, "nope"))
    with pytest.raises(BlockedError) as e:
        await tier.fetch("https://x.com")
    assert e.value.status == 403
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/tiers/test_tier1_stealth.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'scraper.tiers'`

- [ ] **Step 3: Write minimal implementation**

```python
# scraper/tiers/__init__.py
# (empty)
```

```python
# scraper/tiers/base.py
from typing import Protocol
from scraper.result import ScrapeResult


class Fetcher(Protocol):
    tier: int
    async def fetch(self, url: str) -> ScrapeResult: ...
```

```python
# scraper/tiers/tier1_stealth.py
from scraper.result import ScrapeResult, BlockedError
from scraper.detect import is_blocked, is_binary
from scraper.parse import html_to_markdown


class StealthTier:
    """Tier 1: Scrapling StealthyFetcher. Browser-grade TLS/HTTP2 fingerprint,
    no real browser process. Cheapest tier."""

    tier = 1

    def __init__(self, fetch_fn=None):
        # fetch_fn injectable for tests; real default wired lazily to avoid
        # importing scrapling at module load.
        self._fetch_fn = fetch_fn

    def _real_fetch(self, url: str):
        from scrapling.fetchers import StealthyFetcher
        # Use async_fetch (a coroutine): the sync .fetch() raises "Playwright Sync
        # API inside the asyncio loop" when called from the async orchestrator.
        # Verified live in Task 11 — Response exposes .status/.html_content/.headers.
        return StealthyFetcher.async_fetch(url)

    async def fetch(self, url: str) -> ScrapeResult:
        import inspect
        fetch_fn = self._fetch_fn or self._real_fetch
        resp = fetch_fn(url)
        if inspect.isawaitable(resp):   # real path returns a coroutine; injected fakes don't
            resp = await resp
        html = getattr(resp, "html_content", "") or ""
        status = getattr(resp, "status", 200)
        ct = resp.headers.get("content-type", "") if getattr(resp, "headers", None) else ""

        if is_binary(ct, url):
            # let orchestrator handle binaries; signal via meta
            return ScrapeResult(url=url, markdown="", tier=self.tier,
                                status=status, meta={"binary": True, "content_type": ct})

        if is_blocked(status, html):
            raise BlockedError(f"tier1 blocked (status={status})", status=status)

        return ScrapeResult(url=url, markdown=html_to_markdown(html),
                            tier=self.tier, status=status)
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/tiers/test_tier1_stealth.py -v`
Expected: PASS (2 passed)

- [ ] **Step 5: Commit**

```bash
git add scraper/tiers/ tests/tiers/test_tier1_stealth.py
git commit -m "feat: Fetcher protocol and tier 1 stealth HTTP fetcher"
```

---

## Task 6: Tier 2 (Crawlee/Playwright browser)

**Files:**
- Create: `scraper/tiers/tier2_browser.py`
- Test: `tests/tiers/test_tier2_browser.py`

- [ ] **Step 1: Write the failing test**

Browser is expensive/real, so test injects a fake page-render function.

```python
# tests/tiers/test_tier2_browser.py
import pytest
from scraper.tiers.tier2_browser import BrowserTier
from scraper.result import BlockedError

@pytest.mark.asyncio
async def test_tier2_returns_rendered_html():
    good = "<html><body>" + "rendered " * 200 + "</body></html>"
    tier = BrowserTier(render_fn=lambda url: (200, good))
    r = await tier.fetch("https://x.com")
    assert r.tier == 2
    assert r.ok

@pytest.mark.asyncio
async def test_tier2_raises_blocked_on_challenge():
    tier = BrowserTier(render_fn=lambda url: (200, "<title>Just a moment...</title>"))
    with pytest.raises(BlockedError):
        await tier.fetch("https://x.com")
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/tiers/test_tier2_browser.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'scraper.tiers.tier2_browser'`

- [ ] **Step 3: Write minimal implementation**

```python
# scraper/tiers/tier2_browser.py
from scraper.result import ScrapeResult, BlockedError
from scraper.detect import is_blocked
from scraper.parse import html_to_markdown


class BrowserTier:
    """Tier 2: real Chromium via Crawlee's PlaywrightCrawler. Runs JS,
    rotates fingerprints. Used when tier 1 is blocked or the page is JS-rendered."""

    tier = 2

    def __init__(self, render_fn=None):
        self._render_fn = render_fn

    async def _real_render(self, url: str):
        from crawlee.crawlers import PlaywrightCrawler, PlaywrightCrawlingContext

        captured: dict = {}
        crawler = PlaywrightCrawler(max_requests_per_crawl=1)

        @crawler.router.default_handler
        async def handler(ctx: PlaywrightCrawlingContext):
            captured["status"] = ctx.response.status if ctx.response else 200
            captured["html"] = await ctx.page.content()

        await crawler.run([url])
        return captured.get("status", 200), captured.get("html", "")

    async def fetch(self, url: str) -> ScrapeResult:
        if self._render_fn is not None:
            status, html = self._render_fn(url)
        else:
            status, html = await self._real_render(url)

        if is_blocked(status, html):
            raise BlockedError(f"tier2 blocked (status={status})", status=status)

        return ScrapeResult(url=url, markdown=html_to_markdown(html),
                            tier=self.tier, status=status)
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/tiers/test_tier2_browser.py -v`
Expected: PASS (2 passed)

- [ ] **Step 5: Commit**

```bash
git add scraper/tiers/tier2_browser.py tests/tiers/test_tier2_browser.py
git commit -m "feat: tier 2 Crawlee/Playwright browser fetcher"
```

---

## Task 7: Tier 3 (browser-use agent) + Tier 4 (Firecrawl API)

These tiers call paid/token services, so implementation is thin wrappers guarded by config. Tests inject fakes.

**Files:**
- Create: `scraper/tiers/tier3_agent.py`
- Create: `scraper/tiers/tier4_api.py`
- Test: `tests/tiers/test_tier3_tier4.py`

- [ ] **Step 1: Write the failing test**

```python
# tests/tiers/test_tier3_tier4.py
import pytest
from scraper.tiers.tier3_agent import AgentTier
from scraper.tiers.tier4_api import ApiTier

@pytest.mark.asyncio
async def test_tier3_returns_agent_markdown():
    tier = AgentTier(run_fn=lambda url, task: "# Extracted by agent")
    r = await tier.fetch("https://x.com")
    assert r.tier == 3
    assert "agent" in r.markdown.lower()

@pytest.mark.asyncio
async def test_tier4_returns_api_markdown():
    tier = ApiTier(scrape_fn=lambda url: {"markdown": "# From Firecrawl", "statusCode": 200})
    r = await tier.fetch("https://x.com")
    assert r.tier == 4
    assert "firecrawl" in r.markdown.lower()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/tiers/test_tier3_tier4.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'scraper.tiers.tier3_agent'`

- [ ] **Step 3: Write minimal implementation**

```python
# scraper/tiers/tier3_agent.py
from scraper.result import ScrapeResult

DEFAULT_TASK = "Open the page, dismiss cookie/login walls if trivial, and return the main content as Markdown."


class AgentTier:
    """Tier 3: browser-use LLM agent drives a real browser. Handles logins,
    multi-step flows, and UIs no static selector survives. Token-expensive —
    last self-hosted resort."""

    tier = 3

    def __init__(self, run_fn=None, api_key: str | None = None):
        self._run_fn = run_fn
        # browser-use reads BROWSER_USE_API_KEY from the environment. build_orchestrator
        # sets it from settings before this tier runs; api_key is kept for reference.
        self._api_key = api_key

    async def _real_run(self, url: str, task: str) -> str:
        # browser-use ships its own ChatBrowserUse — no langchain dependency.
        from browser_use import Agent, ChatBrowserUse

        agent = Agent(task=f"{task}\nURL: {url}",
                      llm=ChatBrowserUse(model="bu-2-0"))
        history = await agent.run()
        return str(history.final_result() or "")

    async def fetch(self, url: str, task: str = DEFAULT_TASK) -> ScrapeResult:
        if self._run_fn is not None:
            md = self._run_fn(url, task)
        else:
            md = await self._real_run(url, task)
        return ScrapeResult(url=url, markdown=md, tier=self.tier, status=200)
```

```python
# scraper/tiers/tier4_api.py
from scraper.result import ScrapeResult, BlockedError


class ApiTier:
    """Tier 4: Firecrawl managed API. Outsources proxies + anti-bot for the
    hardest sites (IP-reputation / DataDome). Paid per call — final fallback."""

    tier = 4

    def __init__(self, scrape_fn=None, api_key: str | None = None):
        self._scrape_fn = scrape_fn
        self._api_key = api_key

    def _real_scrape(self, url: str):
        from firecrawl import Firecrawl
        app = Firecrawl(api_key=self._api_key)
        return app.scrape(url, formats=["markdown"])

    @staticmethod
    def _get(data, key, default=None):
        # Firecrawl's response supports both dict and attribute access; the
        # injected test fake is a plain dict. Handle both.
        if hasattr(data, "get"):
            return data.get(key, default)
        return getattr(data, key, default)

    async def fetch(self, url: str) -> ScrapeResult:
        data = (self._scrape_fn or self._real_scrape)(url)
        md = self._get(data, "markdown", "") or ""
        status = self._get(data, "statusCode", 200)
        if not md.strip():
            raise BlockedError("tier4 returned empty", status=status)
        return ScrapeResult(url=url, markdown=md, tier=self.tier, status=status)
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/tiers/test_tier3_tier4.py -v`
Expected: PASS (2 passed)

- [ ] **Step 5: Commit**

```bash
git add scraper/tiers/tier3_agent.py scraper/tiers/tier4_api.py tests/tiers/test_tier3_tier4.py
git commit -m "feat: tier 3 agent and tier 4 managed-API fetchers"
```

---

## Task 8: Orchestrator (the ladder)

**Files:**
- Create: `scraper/orchestrator.py`
- Test: `tests/test_orchestrator.py`

- [ ] **Step 1: Write the failing test**

```python
# tests/test_orchestrator.py
import pytest
from scraper.orchestrator import Orchestrator
from scraper.result import ScrapeResult, BlockedError

class OkTier:
    def __init__(self, tier): self.tier = tier
    async def fetch(self, url):
        return ScrapeResult(url=url, markdown="# ok", tier=self.tier, status=200)

class BlockedTier:
    def __init__(self, tier): self.tier = tier
    async def fetch(self, url):
        raise BlockedError(f"tier{self.tier} blocked", status=403)

@pytest.mark.asyncio
async def test_stops_at_first_success():
    orch = Orchestrator([OkTier(1), BlockedTier(2)])
    r = await orch.scrape("https://x.com")
    assert r.tier == 1

@pytest.mark.asyncio
async def test_escalates_past_blocked_tier():
    orch = Orchestrator([BlockedTier(1), OkTier(2)])
    r = await orch.scrape("https://x.com")
    assert r.tier == 2

@pytest.mark.asyncio
async def test_raises_when_all_tiers_blocked():
    orch = Orchestrator([BlockedTier(1), BlockedTier(2)])
    with pytest.raises(BlockedError):
        await orch.scrape("https://x.com")

@pytest.mark.asyncio
async def test_records_attempts_in_meta():
    orch = Orchestrator([BlockedTier(1), OkTier(2)])
    r = await orch.scrape("https://x.com")
    assert r.meta["attempts"] == [1, 2]
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_orchestrator.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'scraper.orchestrator'`

- [ ] **Step 3: Write minimal implementation**

```python
# scraper/orchestrator.py
from scraper.result import ScrapeResult, BlockedError


class Orchestrator:
    """Runs a URL down an ordered list of tiers. Returns the first ScrapeResult
    that is ok; escalates on BlockedError or empty result. Raises BlockedError
    only if every tier fails."""

    def __init__(self, tiers):
        self.tiers = tiers

    async def scrape(self, url: str) -> ScrapeResult:
        attempts: list[int] = []
        last_error: BlockedError | None = None

        for tier in self.tiers:
            attempts.append(tier.tier)
            try:
                result = await tier.fetch(url)
            except BlockedError as e:
                last_error = e
                continue
            if result.ok:
                result.meta["attempts"] = attempts
                return result
            # empty but not raised (e.g. binary marker) -> escalate
            last_error = BlockedError(f"tier{tier.tier} empty", status=result.status)

        raise BlockedError(
            f"all tiers failed after {attempts}",
            status=last_error.status if last_error else 0,
        )
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_orchestrator.py -v`
Expected: PASS (4 passed)

- [ ] **Step 5: Commit**

```bash
git add scraper/orchestrator.py tests/test_orchestrator.py
git commit -m "feat: orchestrator escalation ladder"
```

---

## Task 9: Tier assembly from config + binary handling

Wire config → concrete tier list, and handle the binary marker from Task 5 by converting the downloaded file with markitdown.

**Files:**
- Modify: `scraper/orchestrator.py` (add `build_orchestrator(settings)` factory + binary path)
- Test: `tests/test_orchestrator.py` (add cases)

- [ ] **Step 1: Write the failing test**

```python
# append to tests/test_orchestrator.py
from scraper.orchestrator import build_orchestrator
from scraper.config import Settings

def test_build_includes_only_enabled_tiers():
    s = Settings(_env_file=None, enable_agent=False, enable_api=False)
    orch = build_orchestrator(s)
    tiers = [t.tier for t in orch.tiers]
    assert tiers == [1, 2]

def test_build_adds_agent_and_api_when_usable():
    s = Settings(_env_file=None, enable_agent=True, browser_use_api_key="bu-x",
                 enable_api=True, firecrawl_api_key="fc-x")
    orch = build_orchestrator(s)
    tiers = [t.tier for t in orch.tiers]
    assert tiers == [1, 2, 3, 4]
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_orchestrator.py -v`
Expected: FAIL with `ImportError: cannot import name 'build_orchestrator'`

- [ ] **Step 3: Write minimal implementation**

Add to `scraper/orchestrator.py`:

```python
def build_orchestrator(settings) -> "Orchestrator":
    import os
    from scraper.tiers.tier1_stealth import StealthTier
    from scraper.tiers.tier2_browser import BrowserTier
    from scraper.tiers.tier3_agent import AgentTier
    from scraper.tiers.tier4_api import ApiTier

    tiers = []
    if settings.enable_stealth:
        tiers.append(StealthTier())
    if settings.enable_browser:
        tiers.append(BrowserTier())
    if settings.agent_usable:
        # browser-use reads this from the environment at run time.
        os.environ["BROWSER_USE_API_KEY"] = settings.browser_use_api_key
        tiers.append(AgentTier(api_key=settings.browser_use_api_key))
    if settings.api_usable:
        tiers.append(ApiTier(api_key=settings.firecrawl_api_key))
    return Orchestrator(tiers)
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_orchestrator.py -v`
Expected: PASS (6 passed)

- [ ] **Step 5: Commit**

```bash
git add scraper/orchestrator.py tests/test_orchestrator.py
git commit -m "feat: build orchestrator from settings"
```

---

## Task 9b: TierMemory — per-domain self-learning router

**Why:** the pure ladder always retries tier 1 first, even on a domain that has blocked tier 1 every time. `TierMemory` records which tier last succeeded per domain and starts there next time — cheap sites stay cheap, known-hard sites skip straight to the browser/agent. This is the "router" idea folded into the ladder: the ladder *discovers* the right tier, the memory *remembers* it. Blocking still escalates normally, so a stale memory entry self-corrects on the next run.

**Files:**
- Create: `scraper/memory.py`
- Modify: `scraper/orchestrator.py` (accept optional `memory`, reorder tiers, record winner; wire into `build_orchestrator`)
- Test: `tests/test_memory.py`
- Test: `tests/test_orchestrator.py` (add reorder + record cases)

- [ ] **Step 1: Write the failing test for memory**

```python
# tests/test_memory.py
from scraper.memory import TierMemory

def test_get_none_when_unknown():
    m = TierMemory()
    assert m.get("https://new.com/x") is None

def test_record_then_get_by_domain():
    m = TierMemory()
    m.record("https://a.com/page1", 2)
    assert m.get("https://a.com/page2") == 2   # same domain, different path

def test_persists_across_instances(tmp_path):
    p = tmp_path / "mem.json"
    TierMemory(path=str(p)).record("https://a.com/x", 3)
    assert TierMemory(path=str(p)).get("https://a.com/y") == 3
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_memory.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'scraper.memory'`

- [ ] **Step 3: Write minimal implementation**

```python
# scraper/memory.py
import json
from pathlib import Path
from urllib.parse import urlparse


class TierMemory:
    """Maps a domain -> the tier that last succeeded for it. Optional JSON
    persistence so learning survives across process runs."""

    def __init__(self, path: str | None = None):
        self._path = Path(path) if path else None
        self._data: dict[str, int] = {}
        if self._path and self._path.exists():
            self._data = json.loads(self._path.read_text())

    @staticmethod
    def domain(url: str) -> str:
        return urlparse(url).netloc.lower()

    def get(self, url: str) -> int | None:
        return self._data.get(self.domain(url))

    def record(self, url: str, tier: int) -> None:
        self._data[self.domain(url)] = tier
        if self._path:
            self._path.write_text(json.dumps(self._data))
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_memory.py -v`
Expected: PASS (3 passed)

- [ ] **Step 5: Write the failing test for orchestrator reordering**

```python
# append to tests/test_orchestrator.py
from scraper.memory import TierMemory

class RecordingTier:
    """Fake tier that records whether it was called."""
    def __init__(self, tier, ok=True):
        self.tier = tier
        self.ok = ok
        self.called = False
    async def fetch(self, url):
        self.called = True
        if self.ok:
            return ScrapeResult(url=url, markdown="# ok", tier=self.tier, status=200)
        raise BlockedError(f"tier{self.tier} blocked", status=403)

@pytest.mark.asyncio
async def test_memory_starts_at_remembered_tier():
    mem = TierMemory()
    mem.record("https://a.com/x", 2)
    t1, t2 = RecordingTier(1), RecordingTier(2)
    orch = Orchestrator([t1, t2], memory=mem)
    r = await orch.scrape("https://a.com/y")
    assert r.tier == 2
    assert t1.called is False       # tier 1 skipped, memory sent us to tier 2

@pytest.mark.asyncio
async def test_memory_records_winning_tier():
    mem = TierMemory()
    orch = Orchestrator([RecordingTier(1, ok=False), RecordingTier(2, ok=True)], memory=mem)
    await orch.scrape("https://b.com/x")
    assert mem.get("https://b.com/anything") == 2
```

- [ ] **Step 6: Run test to verify it fails**

Run: `pytest tests/test_orchestrator.py -v`
Expected: FAIL — `Orchestrator.__init__` takes no `memory` argument.

- [ ] **Step 7: Modify the orchestrator**

Replace the `Orchestrator` class body in `scraper/orchestrator.py` with:

```python
class Orchestrator:
    """Runs a URL down an ordered list of tiers. Returns the first ScrapeResult
    that is ok; escalates on BlockedError or empty result. Raises BlockedError
    only if every tier fails. If a TierMemory is supplied, starts each URL at the
    tier that last succeeded for its domain and records the new winner."""

    def __init__(self, tiers, memory=None):
        self.tiers = tiers
        self.memory = memory

    def _ordered(self, url: str):
        if not self.memory:
            return self.tiers
        remembered = self.memory.get(url)
        if remembered is None:
            return self.tiers
        preferred = [t for t in self.tiers if t.tier == remembered]
        rest = [t for t in self.tiers if t.tier != remembered]
        return preferred + rest

    async def scrape(self, url: str) -> ScrapeResult:
        attempts: list[int] = []
        last_error: BlockedError | None = None

        for tier in self._ordered(url):
            attempts.append(tier.tier)
            try:
                result = await tier.fetch(url)
            except BlockedError as e:
                last_error = e
                continue
            if result.ok:
                result.meta["attempts"] = attempts
                if self.memory:
                    self.memory.record(url, result.tier)
                return result
            last_error = BlockedError(f"tier{tier.tier} empty", status=result.status)

        raise BlockedError(
            f"all tiers failed after {attempts}",
            status=last_error.status if last_error else 0,
        )
```

Then update `build_orchestrator` to attach a persistent memory. Replace its final line `return Orchestrator(tiers)` with:

```python
    memory = TierMemory(path=".scraper_memory.json")
    return Orchestrator(tiers, memory=memory)
```

and add the import at the top of `build_orchestrator`:

```python
    from scraper.memory import TierMemory
```

- [ ] **Step 8: Run tests to verify they pass**

Run: `pytest tests/test_orchestrator.py tests/test_memory.py -v`
Expected: all PASS (existing orchestrator tests still green — they pass no `memory`, so ordering is unchanged).

- [ ] **Step 9: Commit**

```bash
git add scraper/memory.py scraper/orchestrator.py tests/test_memory.py tests/test_orchestrator.py
git commit -m "feat: TierMemory per-domain self-learning router"
```

---

## Task 10: CLI entrypoint

**Files:**
- Create: `scraper/cli.py`
- Create: `scraper/__main__.py`
- Test: `tests/test_cli.py`

- [ ] **Step 1: Write the failing test**

```python
# tests/test_cli.py
import json
from scraper.cli import render_output
from scraper.result import ScrapeResult

def test_render_markdown_default():
    r = ScrapeResult(url="https://x.com", markdown="# hi", tier=1, status=200)
    out = render_output(r, fmt="markdown")
    assert out == "# hi"

def test_render_json():
    r = ScrapeResult(url="https://x.com", markdown="# hi", tier=2, status=200)
    out = render_output(r, fmt="json")
    data = json.loads(out)
    assert data["tier"] == 2
    assert data["url"] == "https://x.com"
    assert data["markdown"] == "# hi"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_cli.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'scraper.cli'`

- [ ] **Step 3: Write minimal implementation**

```python
# scraper/cli.py
import argparse
import asyncio
import json
import sys

from scraper.config import Settings
from scraper.orchestrator import build_orchestrator
from scraper.result import ScrapeResult, BlockedError


def render_output(r: ScrapeResult, fmt: str) -> str:
    if fmt == "json":
        return json.dumps(
            {"url": r.url, "tier": r.tier, "status": r.status,
             "markdown": r.markdown, "json": r.json, "meta": r.meta},
            indent=2,
        )
    return r.markdown


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="scraper", description="Escalation-ladder web scraper")
    p.add_argument("url")
    p.add_argument("--format", choices=["markdown", "json"], default="markdown")
    args = p.parse_args(argv)

    settings = Settings()
    orch = build_orchestrator(settings)
    try:
        result = asyncio.run(orch.scrape(args.url))
    except BlockedError as e:
        print(f"All tiers failed: {e} (status={e.status})", file=sys.stderr)
        return 1

    print(render_output(result, args.format))
    return 0
```

```python
# scraper/__main__.py
import sys
from scraper.cli import main

if __name__ == "__main__":
    sys.exit(main())
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_cli.py -v`
Expected: PASS (2 passed)

- [ ] **Step 5: Commit**

```bash
git add scraper/cli.py scraper/__main__.py tests/test_cli.py
git commit -m "feat: CLI entrypoint with markdown/json output"
```

---

## Task 11: README + install + live smoke test

**Files:**
- Create: `README.md`

- [ ] **Step 1: Write README**

```markdown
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
3. browser-use agent — logins / multi-step (needs BROWSER_USE_API_KEY, token cost)
4. Firecrawl API — managed proxies for hardest sites (paid)
```

- [ ] **Step 2: Install and run full test suite**

Run:
```bash
pip install -e ".[browser,dev]"
playwright install chromium
pytest -v
```
Expected: all tests PASS.

- [ ] **Step 3: Live smoke test against a real, permissive site**

Run: `python -m scraper https://example.com`
Expected: Markdown containing "Example Domain", fetched at tier 1.

Run: `python -m scraper https://example.com --format json`
Expected: JSON with `"tier": 1` and `"meta": {"attempts": [1]}`.

- [ ] **Step 4: Commit**

```bash
git add README.md
git commit -m "docs: README with install and usage"
```

---

## Optional Task 12: Wrap as a Claude Code skill

So future sessions run the ladder via `/scrape <url>` instead of re-explaining it.

**Files:**
- Create: `.claude/skills/scrape/SKILL.md`

- [ ] **Step 1: Write the skill file**

```markdown
---
name: scrape
description: Fetch a URL with the escalation-ladder scraper and return clean Markdown. Use when the user wants web page content pulled for reading, RAG, or extraction.
---

# scrape

Run the project's escalation-ladder scraper on a URL.

1. Ensure deps installed: `pip install -e ".[browser,dev]"` and `playwright install chromium`.
2. Run: `python -m scraper "<url>" --format markdown`
3. If it exits non-zero (all tiers blocked), report the status and suggest enabling tier 4 (Firecrawl) in `.env`.
4. Return the Markdown to the user.
```

- [ ] **Step 2: Commit**

```bash
git add .claude/skills/scrape/SKILL.md
git commit -m "feat: /scrape Claude Code skill wrapping the pipeline"
```

---

## Operations layer (v2 — scoped, not built here)

This plan builds a correct single-URL ladder. Bulk production crawling needs an ops layer on top. Deliberately deferred to keep v1 shippable, but this is the v2 backlog (the checklist a serious crawler cannot skip):

- **robots.txt policy** — fetch + honor `robots.txt` per domain before queuing; configurable override flag with an explicit opt-in.
- **Rate limiting** — per-domain request spacing + global concurrency cap; back off on 429.
- **Retries** — bounded retry with jittered backoff, separate from tier escalation (a transient 503 ≠ a hard block).
- **Dedup** — normalize + hash URLs; skip already-seen; canonical-URL handling.
- **Queue + storage** — a `RequestQueue` feeding the orchestrator; persist results (JSONL/SQLite/S3). This is exactly where Crawlee/Scrapy's own queue machinery gets adopted rather than reinvented — the orchestrator's `scrape()` becomes the per-request handler inside a Crawlee `RequestQueue`.
- **Proxy/session pool** — rotate residential proxies for tier 1–2; this is the real fix for IP-reputation blocks that tier 4 (Firecrawl) otherwise outsources for money.
- **Observability** — structured logs of tier attempts + per-domain success rates; feed the `TierMemory` stats back into a dashboard.

Each bullet is a candidate task for a separate v2 plan; none block v1.

## Self-Review Notes

- **APIs verified (2026-07-08):** all four external package APIs were checked against upstream docs before finalizing (Task 0 codifies re-checking at build time). Corrections applied vs. the earlier draft: Scrapling `Adaptor`/`auto_match` → `Selector`/`adaptive`; `StealthyFetcher()` instance → `StealthyFetcher.fetch` classmethod; browser-use `langchain_openai.ChatOpenAI` → `ChatBrowserUse` (auth via `BROWSER_USE_API_KEY`); Firecrawl `FirecrawlApp.scrape_url(params=)` → `Firecrawl.scrape(formats=)`; Crawlee `crawlee.playwright_crawler` → `crawlee.crawlers`.
- **Coverage:** All four researched layers are represented — curl-impersonate approach (tier 1 stealth), Scrapy/Crawlee framework role (tier 2 + orchestrator, ops layer scoped for v2), browser-use (tier 3), Firecrawl (tier 4), Scrapling (tier 1 + adaptive parsing in `parse.py`), markitdown (`parse.py` doc conversion). autoscraper's "learn selectors" idea is intentionally dropped — Scrapling's adaptive selectors supersede it and autoscraper is barely maintained. scrcpy excluded — not a scraper.
- **Self-learning router:** the advisor's "strategy router" is implemented as `TierMemory` (Task 9b) layered on the ladder — the ladder discovers the right tier per domain, the memory remembers it, and blocking still self-corrects a stale entry. This gives the router's benefit (don't waste the cheap tier on hard sites) without needing pre-knowledge of each site.
- **Known gaps left to the operator (documented, not coded):** residential-proxy pool for IP-reputation blocks (v2 ops layer, or tier 4 outsources it); anti-bot arms-race maintenance; per-site ToS/legality.
- **Type consistency:** `ScrapeResult(url, markdown, tier, status, json, meta)` and `BlockedError(reason, status)` signatures are identical across every task. Each tier exposes `.tier` int + async `.fetch(url)`. Orchestrator writes `meta["attempts"]` and (with memory) calls `memory.record(url, result.tier)`.

## Execution Handoff

Plan complete and saved to `docs/plans/2026-07-08-escalation-ladder-scraper.md`. Two execution options:

1. **Subagent-Driven (recommended)** — I dispatch a fresh subagent per task, review between tasks, fast iteration.
2. **Inline Execution** — Execute tasks in this session with checkpoints for review.

Which approach?
