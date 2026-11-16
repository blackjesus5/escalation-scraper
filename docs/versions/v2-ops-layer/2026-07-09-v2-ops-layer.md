# Scraper v2: Re-probe + CLI CSS Extract + Bulk Ops Layer

**Goal:** Add the three v2 backlog items — TierMemory downgrade re-probe, a free CSS-selector extraction path on the CLI, and a bulk crawl ops layer (queue, robots.txt, dedup, rate limiting, proxy rotation) — without breaking the single-URL v1 flow.

**Architecture:** Three independent additions. (1) `TierMemory` gains an optional re-probe rate so it occasionally retries the cheap tier and downgrades. (2) `ScrapeResult` carries the source `html` so the existing `extract_fields` can be wired to a `--css` CLI flag. (3) A new `crawl.py` adds a `Crawler` that drives the existing `Orchestrator` over many URLs with a robots policy, dedup set, per-domain rate limiter, and round-robin proxy pool.

**Tech Stack:** Python 3.11+ stdlib (`asyncio`, `urllib.robotparser`, `random`), existing scraper modules. No new deps.

---

## Feature 1 — TierMemory re-probe (downgrade)

Memory currently only climbs. Add an occasional forced start at tier 1 so a site that got easier is re-discovered and the record downgrades.

### Task 1.1: reprobe decision in TierMemory

**Files:**
- Modify: `scraper/memory.py`
- Test: `tests/test_memory.py`

- [ ] **Step 1: failing test**

```python
# append to tests/test_memory.py
from scraper.memory import TierMemory

def test_reprobe_never_when_rate_zero():
    mem = TierMemory(reprobe_rate=0.0, rng=lambda: 0.0)
    assert mem.should_reprobe() is False

def test_reprobe_always_when_rate_one():
    mem = TierMemory(reprobe_rate=1.0, rng=lambda: 0.99)
    assert mem.should_reprobe() is True

def test_reprobe_boundary_uses_strict_less_than():
    # rng() == rate must NOT trigger (rng draws [0,1); rate 0.05 fires ~5%)
    mem = TierMemory(reprobe_rate=0.05, rng=lambda: 0.05)
    assert mem.should_reprobe() is False
    mem2 = TierMemory(reprobe_rate=0.05, rng=lambda: 0.049)
    assert mem2.should_reprobe() is True
```

- [ ] **Step 2: run — FAIL** (`TypeError: unexpected keyword 'reprobe_rate'`)

Run: `.venv/bin/pytest tests/test_memory.py -v`

- [ ] **Step 3: implement**

```python
# scraper/memory.py — update __init__ signature and add method
import random  # at top

    def __init__(self, path: str | None = None, reprobe_rate: float = 0.0, rng=None):
        self._path = Path(path) if path else None
        self._data: dict[str, int] = {}
        self._reprobe_rate = reprobe_rate
        self._rng = rng or random.random   # returns float in [0, 1)
        if self._path and self._path.exists():
            self._data = json.loads(self._path.read_text())

    def should_reprobe(self) -> bool:
        """True with probability reprobe_rate; when true the orchestrator ignores
        the remembered tier and starts from the cheapest, letting an easier site
        downgrade its record."""
        return self._rng() < self._reprobe_rate
```

- [ ] **Step 4: run — PASS**

- [ ] **Step 5: commit** `feat: TierMemory reprobe decision`

### Task 1.2: orchestrator honors reprobe

**Files:**
- Modify: `scraper/orchestrator.py` (`_ordered`)
- Modify: `scraper/config.py` (add `reprobe_rate`)
- Modify: `scraper/orchestrator.py` (`build_orchestrator` passes rate)
- Test: `tests/test_orchestrator.py`

- [ ] **Step 1: failing test**

```python
# append to tests/test_orchestrator.py
@pytest.mark.asyncio
async def test_reprobe_ignores_memory_and_starts_cheap():
    mem = TierMemory(reprobe_rate=1.0, rng=lambda: 0.0)  # always reprobe
    mem.record("https://a.com/x", 2)
    t1, t2 = RecordingTier(1), RecordingTier(2)
    orch = Orchestrator([t1, t2], memory=mem)
    r = await orch.scrape("https://a.com/y")
    assert r.tier == 1          # started cheap despite memory saying 2
    assert t1.called is True

@pytest.mark.asyncio
async def test_no_reprobe_uses_memory():
    mem = TierMemory(reprobe_rate=0.0)
    mem.record("https://a.com/x", 2)
    t1, t2 = RecordingTier(1), RecordingTier(2)
    orch = Orchestrator([t1, t2], memory=mem)
    r = await orch.scrape("https://a.com/y")
    assert r.tier == 2
    assert t1.called is False
```

- [ ] **Step 2: run — FAIL**

- [ ] **Step 3: implement** — in `_ordered`, short-circuit when reprobing:

```python
    def _ordered(self, url: str):
        if not self.memory:
            return self.tiers
        if self.memory.should_reprobe():
            return self.tiers            # forced cheap-first re-probe
        remembered = self.memory.get(url)
        if remembered is None:
            return self.tiers
        preferred = [t for t in self.tiers if t.tier == remembered]
        rest = [t for t in self.tiers if t.tier != remembered]
        return preferred + rest
```

Add to `config.py`: `reprobe_rate: float = 0.05` (env `SCRAPER_REPROBE_RATE`).
In `build_orchestrator`: `TierMemory(path=".scraper_memory.json", reprobe_rate=settings.reprobe_rate)`.

- [ ] **Step 4: run — PASS**

- [ ] **Step 5: commit** `feat: orchestrator reprobe downgrades memory`

---

## Feature 2 — free CSS extract on the CLI

`extract_fields` exists but is Python-only. Wire it to `--css`. Requires the source HTML, which tiers currently discard — so carry it on `ScrapeResult`.

### Task 2.1: ScrapeResult carries source html

**Files:**
- Modify: `scraper/result.py`
- Modify: `scraper/tiers/tier1_stealth.py`, `scraper/tiers/tier2_browser.py`
- Test: `tests/test_result.py`, `tests/tiers/test_tier1_stealth.py`

- [ ] **Step 1: failing test**

```python
# append to tests/test_result.py
def test_result_defaults_html_none():
    from scraper.result import ScrapeResult
    r = ScrapeResult(url="u", markdown="m", tier=1, status=200)
    assert r.html is None
```

```python
# append to tests/tiers/test_tier1_stealth.py
@pytest.mark.asyncio
async def test_tier1_carries_source_html():
    good = "<html><body>" + "hello " * 200 + "</body></html>"
    tier = StealthTier(fetch_fn=lambda url: FakeResp(200, good))
    r = await tier.fetch("https://x.com")
    assert r.html is not None and "hello" in r.html
```

- [ ] **Step 2: run — FAIL** (`TypeError` / `AttributeError html`)

- [ ] **Step 3: implement**

`result.py`: add field after `json`:
```python
    html: str | None = None
```

`tier1_stealth.py`: in the final return, add `html=html`:
```python
        return ScrapeResult(url=url, markdown=html_to_markdown(html),
                            tier=self.tier, status=status, html=html)
```

`tier2_browser.py`: same — pass the rendered `html` into the returned `ScrapeResult(..., html=html)`.

- [ ] **Step 4: run — PASS**

- [ ] **Step 5: commit** `feat: carry source html on ScrapeResult`

### Task 2.2: `--css` CLI flag

**Files:**
- Modify: `scraper/cli.py`
- Test: `tests/test_cli.py`

- [ ] **Step 1: failing test**

```python
# append to tests/test_cli.py
from scraper.cli import _parse_css_selectors

def test_parse_css_selectors():
    sel = _parse_css_selectors("price=.price,title=#name")
    assert sel == {"price": ".price", "title": "#name"}

def test_parse_css_selectors_skips_malformed():
    sel = _parse_css_selectors("price=.price,garbage,x=.y")
    assert sel == {"price": ".price", "x": ".y"}
```

- [ ] **Step 2: run — FAIL** (`ImportError _parse_css_selectors`)

- [ ] **Step 3: implement** in `cli.py`:

```python
from scraper.parse import extract_fields

def _parse_css_selectors(spec: str) -> dict[str, str]:
    """'price=.price,title=#name' -> {'price': '.price', 'title': '#name'}.
    Silently skips entries without exactly one '='."""
    out = {}
    for part in spec.split(","):
        if part.count("=") != 1:
            continue
        name, css = part.split("=")
        name, css = name.strip(), css.strip()
        if name and css:
            out[name] = css
    return out
```

Add arg: `p.add_argument("--css", metavar="SPEC", help="Free CSS extraction: 'name=.sel,...'. Works on HTML tiers (1-2).")`

In `main`, after building orchestrator and getting `result` (the normal ladder path), before printing:
```python
    if args.css:
        selectors = _parse_css_selectors(args.css)
        if not result.html:
            print("--css needs page HTML; this URL resolved via a non-HTML tier "
                  "(agent/API). Use --extract instead.", file=sys.stderr)
            return 1
        fields = extract_fields(result.html, selectors)
        print(json.dumps(fields, indent=2, ensure_ascii=False))
        return 0
```

- [ ] **Step 4: run — PASS**

- [ ] **Step 5: commit** `feat: --css free selector extraction on CLI`

---

## Feature 3 — bulk crawl ops layer

New `crawl.py`. Reuses the existing `Orchestrator` per URL, adds the operational concerns around it.

### Task 3.1: RobotsPolicy

**Files:**
- Create: `scraper/ops/__init__.py`, `scraper/ops/robots.py`
- Test: `tests/ops/test_robots.py`

- [ ] **Step 1: failing test**

```python
# tests/ops/test_robots.py
import pytest
from scraper.ops.robots import RobotsPolicy

ROBOTS = "User-agent: *\nDisallow: /private\n"

@pytest.mark.asyncio
async def test_allows_public_path():
    pol = RobotsPolicy(fetch_fn=lambda base: ROBOTS)
    assert await pol.allowed("https://x.com/public/page") is True

@pytest.mark.asyncio
async def test_blocks_disallowed_path():
    pol = RobotsPolicy(fetch_fn=lambda base: ROBOTS)
    assert await pol.allowed("https://x.com/private/secret") is False

@pytest.mark.asyncio
async def test_missing_robots_allows_all():
    pol = RobotsPolicy(fetch_fn=lambda base: None)   # no robots.txt
    assert await pol.allowed("https://x.com/anything") is True

@pytest.mark.asyncio
async def test_caches_per_domain():
    calls = []
    def fetch(base):
        calls.append(base)
        return ROBOTS
    pol = RobotsPolicy(fetch_fn=fetch)
    await pol.allowed("https://x.com/a")
    await pol.allowed("https://x.com/b")
    assert len(calls) == 1   # fetched robots.txt once per domain
```

- [ ] **Step 2: run — FAIL**

- [ ] **Step 3: implement**

```python
# scraper/ops/__init__.py  (empty)
```

```python
# scraper/ops/robots.py
from urllib.parse import urlparse, urlunparse
from urllib.robotparser import RobotFileParser

USER_AGENT = "escalation-scraper"


class RobotsPolicy:
    """Per-domain robots.txt gate. Fetches and caches each domain's robots once;
    a missing/unfetchable robots.txt is treated as allow-all (standard convention)."""

    def __init__(self, fetch_fn=None, user_agent: str = USER_AGENT):
        self._fetch_fn = fetch_fn
        self._ua = user_agent
        self._cache: dict[str, RobotFileParser | None] = {}

    def _robots_url(self, url: str) -> str:
        p = urlparse(url)
        return urlunparse((p.scheme, p.netloc, "/robots.txt", "", "", ""))

    async def _default_fetch(self, robots_url: str):
        import urllib.request
        try:
            with urllib.request.urlopen(robots_url, timeout=10) as r:
                return r.read().decode("utf-8", "replace")
        except Exception:
            return None

    async def allowed(self, url: str) -> bool:
        domain = urlparse(url).netloc.lower()
        if domain not in self._cache:
            robots_url = self._robots_url(url)
            if self._fetch_fn is not None:
                text = self._fetch_fn(robots_url)
            else:
                text = await self._default_fetch(robots_url)
            if text is None:
                self._cache[domain] = None
            else:
                rp = RobotFileParser()
                rp.parse(text.splitlines())
                self._cache[domain] = rp
        rp = self._cache[domain]
        if rp is None:
            return True
        return rp.can_fetch(self._ua, url)
```

- [ ] **Step 4: run — PASS**

- [ ] **Step 5: commit** `feat: robots.txt policy`

### Task 3.2: RateLimiter (per-domain)

**Files:**
- Create: `scraper/ops/ratelimit.py`
- Test: `tests/ops/test_ratelimit.py`

- [ ] **Step 1: failing test**

```python
# tests/ops/test_ratelimit.py
import pytest
from scraper.ops.ratelimit import RateLimiter

@pytest.mark.asyncio
async def test_first_call_no_wait():
    waited = []
    rl = RateLimiter(min_interval_s=1.0, clock=lambda: 100.0, sleep=lambda s: waited.append(s))
    await rl.acquire("x.com")
    assert waited == []

@pytest.mark.asyncio
async def test_second_call_waits_remaining_interval():
    t = [100.0]
    waited = []
    rl = RateLimiter(min_interval_s=1.0, clock=lambda: t[0], sleep=lambda s: waited.append(s))
    await rl.acquire("x.com")        # records t=100
    t[0] = 100.4                     # 0.4s later
    await rl.acquire("x.com")
    assert waited == [pytest.approx(0.6)]   # waited the remaining 0.6s

@pytest.mark.asyncio
async def test_per_domain_independent():
    waited = []
    rl = RateLimiter(min_interval_s=1.0, clock=lambda: 100.0, sleep=lambda s: waited.append(s))
    await rl.acquire("a.com")
    await rl.acquire("b.com")        # different domain, no wait
    assert waited == []
```

- [ ] **Step 2: run — FAIL**

- [ ] **Step 3: implement**

```python
# scraper/ops/ratelimit.py
import asyncio
import time


class RateLimiter:
    """Enforces a minimum interval between requests to the same domain.
    clock/sleep injectable for deterministic tests."""

    def __init__(self, min_interval_s: float = 1.0, clock=None, sleep=None):
        self._interval = min_interval_s
        self._clock = clock or time.monotonic
        self._sleep = sleep or asyncio.sleep
        self._last: dict[str, float] = {}

    async def acquire(self, domain: str) -> None:
        now = self._clock()
        last = self._last.get(domain)
        if last is not None:
            elapsed = now - last
            if elapsed < self._interval:
                await self._sleep(self._interval - elapsed)
        # record the time the slot is granted (post-wait)
        self._last[domain] = self._clock()
```

Note: with injected constant clock the post-wait timestamp equals `now`; tests assert on `waited`, not internal state.

- [ ] **Step 4: run — PASS**

- [ ] **Step 5: commit** `feat: per-domain rate limiter`

### Task 3.3: ProxyPool

**Files:**
- Create: `scraper/ops/proxies.py`
- Test: `tests/ops/test_proxies.py`

- [ ] **Step 1: failing test**

```python
# tests/ops/test_proxies.py
from scraper.ops.proxies import ProxyPool

def test_empty_pool_returns_none():
    assert ProxyPool([]).next() is None

def test_round_robin_cycles():
    pool = ProxyPool(["http://a", "http://b"])
    assert [pool.next() for _ in range(4)] == ["http://a", "http://b", "http://a", "http://b"]
```

- [ ] **Step 2: run — FAIL**

- [ ] **Step 3: implement**

```python
# scraper/ops/proxies.py
from itertools import cycle


class ProxyPool:
    """Round-robin proxy URLs. Empty pool -> None (direct connection).
    Wired into tier 1's real fetch as a pass-through; tier 3 cloud has its own
    residential proxies and ignores this."""

    def __init__(self, proxies: list[str]):
        self._proxies = list(proxies)
        self._cycle = cycle(self._proxies) if self._proxies else None

    def next(self) -> str | None:
        if self._cycle is None:
            return None
        return next(self._cycle)
```

- [ ] **Step 4: run — PASS**

- [ ] **Step 5: commit** `feat: round-robin proxy pool`

### Task 3.4: Crawler (queue + dedup + concurrency, wiring the above)

**Files:**
- Create: `scraper/crawl.py`
- Test: `tests/test_crawl.py`

- [ ] **Step 1: failing test**

```python
# tests/test_crawl.py
import pytest
from scraper.crawl import Crawler
from scraper.result import ScrapeResult

class FakeOrch:
    def __init__(self): self.seen = []
    async def scrape(self, url):
        self.seen.append(url)
        return ScrapeResult(url=url, markdown=f"# {url}", tier=1, status=200)

@pytest.mark.asyncio
async def test_crawls_all_urls():
    orch = FakeOrch()
    c = Crawler(orch, respect_robots=False)
    results = [r async for r in c.crawl(["https://x.com/a", "https://x.com/b"])]
    assert {r.url for r in results} == {"https://x.com/a", "https://x.com/b"}

@pytest.mark.asyncio
async def test_dedup_skips_repeats():
    orch = FakeOrch()
    c = Crawler(orch, respect_robots=False)
    results = [r async for r in c.crawl(["https://x.com/a", "https://x.com/a"])]
    assert len(results) == 1
    assert orch.seen == ["https://x.com/a"]

@pytest.mark.asyncio
async def test_robots_blocks_url():
    orch = FakeOrch()
    class DenyAll:
        async def allowed(self, url): return False
    c = Crawler(orch, robots=DenyAll(), respect_robots=True)
    results = [r async for r in c.crawl(["https://x.com/blocked"])]
    assert results == []
    assert orch.seen == []

@pytest.mark.asyncio
async def test_failed_url_is_skipped_not_fatal():
    from scraper.result import BlockedError
    class FlakyOrch:
        async def scrape(self, url):
            if "bad" in url:
                raise BlockedError("all tiers failed", status=403)
            return ScrapeResult(url=url, markdown="ok", tier=1, status=200)
    c = Crawler(FlakyOrch(), respect_robots=False)
    results = [r async for r in c.crawl(["https://x.com/bad", "https://x.com/good"])]
    assert {r.url for r in results} == {"https://x.com/good"}
```

- [ ] **Step 2: run — FAIL**

- [ ] **Step 3: implement**

```python
# scraper/crawl.py
import asyncio
from urllib.parse import urlparse

from scraper.result import BlockedError
from scraper.ops.robots import RobotsPolicy
from scraper.ops.ratelimit import RateLimiter


class Crawler:
    """Drives an Orchestrator over many URLs with dedup, robots.txt, per-domain
    rate limiting, and bounded concurrency. Failures skip the URL rather than
    aborting the crawl. Yields ScrapeResults as they complete."""

    def __init__(self, orchestrator, robots=None, rate_limiter=None,
                 respect_robots: bool = True, concurrency: int = 4,
                 min_interval_s: float = 1.0):
        self._orch = orchestrator
        self._robots = robots or RobotsPolicy()
        self._respect_robots = respect_robots
        self._rate = rate_limiter or RateLimiter(min_interval_s=min_interval_s)
        self._sem = asyncio.Semaphore(concurrency)
        self._seen: set[str] = set()

    async def _one(self, url: str):
        if url in self._seen:
            return None
        self._seen.add(url)
        if self._respect_robots and not await self._robots.allowed(url):
            return None
        async with self._sem:
            await self._rate.acquire(urlparse(url).netloc.lower())
            try:
                return await self._orch.scrape(url)
            except BlockedError:
                return None

    async def crawl(self, urls):
        tasks = [asyncio.create_task(self._one(u)) for u in urls]
        for task in asyncio.as_completed(tasks):
            result = await task
            if result is not None:
                yield result
```

- [ ] **Step 4: run — PASS**

- [ ] **Step 5: commit** `feat: bulk Crawler with dedup, robots, rate limit, concurrency`

### Task 3.5: wire proxy pool into tier 1 real fetch

**Files:**
- Modify: `scraper/tiers/tier1_stealth.py`
- Modify: `scraper/config.py` (proxy list), `scraper/orchestrator.py` (pass pool)
- Test: `tests/tiers/test_tier1_stealth.py`

- [ ] **Step 1: failing test**

```python
# append to tests/tiers/test_tier1_stealth.py
@pytest.mark.asyncio
async def test_tier1_passes_proxy_to_fetch():
    captured = {}
    def fake(url, proxy=None):
        captured["proxy"] = proxy
        return FakeResp(200, "<html><body>" + "hi " * 200 + "</body></html>")
    class OnePool:
        def next(self): return "http://p1"
    tier = StealthTier(fetch_fn=fake, proxy_pool=OnePool())
    await tier.fetch("https://x.com")
    assert captured["proxy"] == "http://p1"
```

- [ ] **Step 2: run — FAIL**

- [ ] **Step 3: implement** — `StealthTier.__init__` gains `proxy_pool=None`; in `fetch`, compute `proxy = self._proxy_pool.next() if self._proxy_pool else None` and call `fetch_fn(url, proxy=proxy)` when a pool is set (keep the no-arg call when no pool, so existing fakes still work):

```python
    def __init__(self, fetch_fn=None, convert_bytes_fn=None, proxy_pool=None):
        ...
        self._proxy_pool = proxy_pool

    def _real_fetch(self, url: str, proxy=None):
        from scrapling.fetchers import StealthyFetcher
        if proxy:
            return StealthyFetcher.async_fetch(url, proxy=proxy)
        return StealthyFetcher.async_fetch(url)

    async def fetch(self, url: str) -> ScrapeResult:
        fetch_fn = self._fetch_fn or self._real_fetch
        if self._proxy_pool is not None:
            resp = fetch_fn(url, proxy=self._proxy_pool.next())
        else:
            resp = fetch_fn(url)
        ...
```

`config.py`: `proxies: list[str] = []` (env `SCRAPER_PROXIES`, comma-separated — pydantic parses JSON or CSV; document CSV).
`build_orchestrator`: build `ProxyPool(settings.proxies)` and pass to `StealthTier(proxy_pool=pool)` only if non-empty.

- [ ] **Step 4: run — PASS**

- [ ] **Step 5: commit** `feat: proxy rotation in tier 1`

### Task 3.6: `--crawl` CLI

**Files:**
- Modify: `scraper/cli.py`
- Test: `tests/test_cli.py`

- [ ] **Step 1: failing test**

```python
# append to tests/test_cli.py
from scraper.cli import _read_urls

def test_read_urls_from_lines(tmp_path):
    f = tmp_path / "urls.txt"
    f.write_text("https://a.com\n\nhttps://b.com\n# comment\n")
    assert _read_urls(str(f)) == ["https://a.com", "https://b.com"]
```

- [ ] **Step 2: run — FAIL**

- [ ] **Step 3: implement** in `cli.py`:

```python
def _read_urls(path: str) -> list[str]:
    """One URL per line; blank lines and #comments skipped. '-' reads stdin."""
    import sys as _sys
    text = _sys.stdin.read() if path == "-" else open(path, encoding="utf-8").read()
    urls = []
    for line in text.splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            urls.append(line)
    return urls
```

Add arg `p.add_argument("--crawl", metavar="FILE", help="Bulk crawl: file of URLs (one per line), or '-' for stdin. Outputs JSONL.")`.

In `main`, before the single-URL path (`--crawl` takes over `url` as optional): if `args.crawl`, read URLs, build orchestrator, build `Crawler`, run the async generator, print one JSON object per line (`{"url","tier","status","markdown"}`), return 0. Make the positional `url` optional (`nargs="?"`) so `--crawl` can run without it; error if neither given.

- [ ] **Step 4: run — PASS**

- [ ] **Step 5: commit** `feat: --crawl bulk CLI (JSONL output)`

---

## Task 4: docs + full suite + live smoke

**Files:**
- Modify: `README.md`

- [ ] **Step 1** — README: document `--css`, `--crawl`, and the new env vars (`SCRAPER_REPROBE_RATE`, `SCRAPER_PROXIES`). Update "Known limitations": remove the three now-done items, note proxy live-path is untested without a proxy, and that `--css` works only on HTML tiers.

- [ ] **Step 2** — full suite: `.venv/bin/pytest -q` → all pass.

- [ ] **Step 3** — live smoke (free): `--css` against a real static site.

```bash
.venv/bin/python -m scraper "https://quotes.toscrape.com" \
  --css "first_quote=.quote .text,first_author=.quote .author"
```
Expected: JSON with the first quote text + author.

- [ ] **Step 4** — live smoke (free): `--crawl` over 2 static URLs via a temp file; expect 2 JSONL lines.

- [ ] **Step 5** — commit `docs: v2 ops layer usage and limits`

---

## Self-Review Notes

- **Independence:** Feature 1/2/3 touch different code; only `cli.py` and `config.py` are shared, edited additively.
- **No v1 regressions:** every new tier/orchestrator param defaults to the v1 behavior (no pool → no-arg fetch; `reprobe_rate` default is 0.05 but memory absent → unchanged; `html`/`--css`/`--crawl` are additive).
- **Determinism:** rng, clock, sleep, robots fetch, and orchestrator are all injectable so the suite stays offline and fast.
- **Honest edge:** the proxy *rotation logic* is tested, but the live Scrapling `proxy=` plumbing is not (no proxies to test with) — documented in README.
- **Type consistency:** `ScrapeResult(url, markdown, tier, status, json, meta, html)`; `Crawler.crawl` yields `ScrapeResult`; `ProxyPool.next()`, `RateLimiter.acquire(domain)`, `RobotsPolicy.allowed(url)`, `TierMemory.should_reprobe()`.
