# Scraper v3 (phases 1–2): Verdicts, Rate-Limit Waiting, Embedded Data, Pinned Tiers — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Make the escalation ladder decide *why* a fetch failed and act on that: wait on rate limits instead of escalating, skip doomed free tiers on IP bans, read embedded JSON instead of starting a browser, and let the user pin a starting tier per site.

**Architecture:** A new `scraper/gate.py` classifies every response into a `Verdict` (OK, INCOMPLETE, CHALLENGE, RATE_LIMITED, BLOCKED_IP, BLOCKED) with a human-readable reason. Tiers raise `BlockedError` carrying that verdict plus any `Retry-After`. The `Orchestrator` turns verdicts into actions and records a per-URL trace. Tier 0 gets a hook that rescues JS-shell pages by extracting `__NEXT_DATA__`, `__NUXT_DATA__` or `window.__INITIAL_STATE__`. Config gains `SCRAPER_PINS`.

**Tech Stack:** Python 3.11, stdlib (`re`, `json`, `enum`, `email.utils`, `asyncio`, `time`, `urllib.parse`), pydantic-settings, pytest + pytest-asyncio. No new dependencies.

**Design source:** `docs/2-versions/v3-layer-aware-ladder/design.md`, sections 3 and 4.1–4.4. This plan covers **phases 1 and 2** of that design. Phases 3–6 are scoped at the end and each gets its own plan once these land, because they depend on live behaviour (proxy provider, Scrapling session reuse) that should be verified first.

**Conventions in this repo:**
- Run everything from `escalation-scraper` with the venv active (`source .venv/bin/activate`). See `docs/1-getting-started/install.md`.
- Tests are offline: tiers take injectable `fetch_fn` / `render_fn` fakes. `tests/conftest.py` strips `SCRAPER_*` env vars, so tests see defaults.
- `Settings(_env_file=None, ...)` in tests, never the real `.env`.
- Work on a branch, e.g. `git switch -c feat/v3-phase1-2`.

---

## File structure

| File | Status | Responsibility |
|---|---|---|
| `scraper/gate.py` | **Create** | `Verdict` enum, `classify(status, html)`, `cloudflare_error_code()`, `parse_retry_after()`, `header()` |
| `scraper/detect.py` | Modify | `is_blocked()` delegates to `gate.classify()`; markers and `visible_text()` stay here |
| `scraper/result.py` | Modify | `BlockedError` gains `verdict`, `retry_after`, `trace` |
| `scraper/tiers/tier1_stealth.py` | Modify | Raise verdicts; `_on_incomplete()` hook (default: no rescue) |
| `scraper/tiers/tier0_http.py` | Modify | Override `_on_incomplete()` to return embedded data |
| `scraper/tiers/tier2_browser.py` | Modify | Raise verdicts |
| `scraper/parse.py` | Modify | `extract_embedded()`, `embedded_to_markdown()` |
| `scraper/orchestrator.py` | Modify | Verdict-driven loop, rate-limit waits, IP-ban skip, trace, pins |
| `scraper/config.py` | Modify | `rate_limit_retries`, `rate_limit_wait_s`, `pins` |
| `scraper/cli.py` | Modify | Print the trace when all tiers fail |
| `tests/test_gate.py` | **Create** | Gate unit tests |
| `tests/test_result.py`, `tests/test_parse.py`, `tests/test_orchestrator.py`, `tests/test_config.py`, `tests/test_cli.py`, `tests/tiers/test_tier0_http.py`, `tests/tiers/test_tier1_stealth.py`, `tests/tiers/test_tier2_browser.py` | Modify | New tests per task |
| `README.md` | Modify | Document verdicts, rate-limit waiting, pins |

---

# Phase 1: Verdicts, rate-limit waiting, IP-ban skip, trace

### Task 1: The gate — `Verdict`, `classify`, `parse_retry_after`

**Files:**
- Create: `scraper/gate.py`
- Test: `tests/test_gate.py`

- [ ] **Step 1: Write the failing tests**

```python
# tests/test_gate.py
from datetime import datetime, timedelta, timezone
from email.utils import format_datetime

from scraper.gate import Verdict, classify, cloudflare_error_code, header, parse_retry_after

ARTICLE = "<p>" + "Real article text about mountain huts. " * 60 + "</p>"


def test_real_page_is_ok():
    v, _ = classify(200, "<html><body>" + ARTICLE + "</body></html>")
    assert v is Verdict.OK


def test_recaptcha_badge_page_is_ok():
    html = "<style>.grecaptcha-badge{visibility:hidden}</style><body>" + ARTICLE + "</body>"
    assert classify(200, html)[0] is Verdict.OK


def test_http_429_is_rate_limited():
    v, reason = classify(429, "<html><body>slow down</body></html>")
    assert v is Verdict.RATE_LIMITED
    assert "429" in reason


def test_cloudflare_1015_is_rate_limited():
    html = "<html><body><h1>Error 1015</h1><p>You are being rate limited.</p></body></html>"
    assert classify(403, html)[0] is Verdict.RATE_LIMITED


def test_cloudflare_1006_is_ip_block():
    html = '<html><body><span class="cf-error-code">1006</span> Access denied</body></html>'
    v, reason = classify(403, html)
    assert v is Verdict.BLOCKED_IP
    assert "1006" in reason


def test_cloudflare_1020_is_generic_block():
    html = "<html><body>Error 1020 Access denied. The site owner set a firewall rule.</body></html>"
    assert classify(403, html)[0] is Verdict.BLOCKED


def test_article_mentioning_error_code_is_ok():
    # A long 200 page that merely talks about "Error 1015" is not a block page.
    html = "<html><body>" + ARTICLE + "<p>Cloudflare Error 1015 means rate limited.</p></body></html>"
    assert classify(200, html)[0] is Verdict.OK


def test_challenge_page_is_challenge():
    html = "<html><head><title>Just a moment...</title></head><body></body></html>"
    assert classify(403, html)[0] is Verdict.CHALLENGE


def test_cf_chl_opt_on_200_is_challenge():
    html = "<html><body>" + ARTICLE + "<script>window._cf_chl_opt={}</script></body></html>"
    assert classify(200, html)[0] is Verdict.CHALLENGE


def test_plain_403_is_blocked():
    assert classify(403, "<html></html>")[0] is Verdict.BLOCKED


def test_spa_shell_is_incomplete():
    html = "<html><body><div id=root></div><script>" + "x=1;" * 3000 + "</script></body></html>"
    v, reason = classify(200, html)
    assert v is Verdict.INCOMPLETE
    assert "visible" in reason


def test_short_verify_human_page_is_challenge():
    html = "<html><body><p>Verify you are human by completing the action below. " + "x" * 250 + "</p></body></html>"
    assert classify(200, html)[0] is Verdict.CHALLENGE


def test_cloudflare_error_code_reads_span_and_text():
    assert cloudflare_error_code('<span class="cf-error-code">1009</span>') == 1009
    assert cloudflare_error_code("error code: 1015") == 1015
    assert cloudflare_error_code("no code here") is None


def test_retry_after_seconds():
    assert parse_retry_after("30") == 30.0


def test_retry_after_is_capped():
    assert parse_retry_after("9999") == 300.0


def test_retry_after_negative_is_zero():
    assert parse_retry_after("-5") == 0.0


def test_retry_after_http_date():
    now = datetime(2026, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
    when = format_datetime(now + timedelta(seconds=40), usegmt=True)
    assert parse_retry_after(when, now=now) == 40.0


def test_retry_after_missing_or_garbage():
    assert parse_retry_after(None) is None
    assert parse_retry_after("soon") is None


def test_header_is_case_insensitive():
    assert header({"Retry-After": "5"}, "retry-after") == "5"
    assert header({}, "retry-after") is None
    assert header(None, "retry-after") is None
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `python -m pytest tests/test_gate.py -q`
Expected: FAIL with `ModuleNotFoundError: No module named 'scraper.gate'`

- [ ] **Step 3: Write the implementation**

```python
# scraper/gate.py
"""Classify a fetched response into a Verdict, so the orchestrator can pick the
fix for the layer that failed instead of always escalating."""
import re
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from enum import Enum

from scraper.detect import (BLOCK_STATUSES, CHALLENGE_MARKERS, MIN_BODY_CHARS,
                            WEAK_MARKER_MAX_TEXT, WEAK_MARKERS, visible_text)


class Verdict(str, Enum):
    OK = "ok"
    INCOMPLETE = "incomplete"      # JS shell / too little text: try embedded data, then a browser
    CHALLENGE = "challenge"        # Cloudflare interstitial / Turnstile: needs a JS tier
    RATE_LIMITED = "rate_limited"  # 429 / 1015: wait, retry the same tier
    BLOCKED_IP = "blocked_ip"      # 1005-1009: the IP or network is banned
    BLOCKED = "blocked"            # any other refusal (403, 1010, 1020, ...)


RATE_LIMIT_CODES = {1015}
IP_BLOCK_CODES = {1005, 1006, 1007, 1008, 1009}
MAX_RETRY_AFTER_S = 300.0
_CF_CODE = re.compile(r'cf-error-code">\s*(\d{4})|error(?:\s+code)?\s*:?\s*(1\d{3})\b')


def cloudflare_error_code(html_lower: str) -> int | None:
    """The Cloudflare 1xxx code on a block page, from the cf-error-code span or
    'Error 1020' / 'error code: 1015' text. Expects lowercased HTML."""
    m = _CF_CODE.search(html_lower)
    if not m:
        return None
    return int(m.group(1) or m.group(2))


def header(headers, name: str):
    """Case-insensitive header lookup that tolerates None."""
    if not headers:
        return None
    for key, value in headers.items():
        if key.lower() == name.lower():
            return value
    return None


def parse_retry_after(value, now: datetime | None = None) -> float | None:
    """Seconds to wait from a Retry-After header (delta-seconds or HTTP date),
    clamped to [0, MAX_RETRY_AFTER_S]. None if absent or unparseable."""
    if value is None:
        return None
    text = str(value).strip()
    try:
        seconds = float(text)
    except ValueError:
        try:
            when = parsedate_to_datetime(text)
        except (TypeError, ValueError):
            return None
        if when.tzinfo is None:
            when = when.replace(tzinfo=timezone.utc)
        seconds = (when - (now or datetime.now(timezone.utc))).total_seconds()
    return max(0.0, min(seconds, MAX_RETRY_AFTER_S))


def classify(status: int, html: str) -> tuple[Verdict, str]:
    low = html.lower()
    text = visible_text(html).lower()
    # Only trust a 1xxx code on an error status or a short page: long articles
    # about Cloudflare mention codes too.
    code = cloudflare_error_code(low) if (status >= 400 or len(text) < WEAK_MARKER_MAX_TEXT) else None
    if status == 429 or code in RATE_LIMIT_CODES:
        return Verdict.RATE_LIMITED, f"rate limited (HTTP {status}{f', Cloudflare {code}' if code else ''})"
    if code in IP_BLOCK_CODES:
        return Verdict.BLOCKED_IP, f"Cloudflare error {code}: IP or network banned"
    if code is not None:
        return Verdict.BLOCKED, f"Cloudflare error {code}"
    if any(m in low for m in CHALLENGE_MARKERS):
        return Verdict.CHALLENGE, "Cloudflare challenge page"
    if status in BLOCK_STATUSES:
        return Verdict.BLOCKED, f"HTTP {status}"
    if len(text) < MIN_BODY_CHARS:
        return Verdict.INCOMPLETE, f"only {len(text)} visible characters"
    if len(text) < WEAK_MARKER_MAX_TEXT:
        for marker in WEAK_MARKERS:
            if marker in text:
                return Verdict.CHALLENGE, f"short page mentioning '{marker}'"
    return Verdict.OK, "real page"
```

- [ ] **Step 4: Run the tests to verify they pass**

Run: `python -m pytest tests/test_gate.py -q`
Expected: `19 passed`

- [ ] **Step 5: Commit**

```bash
git add scraper/gate.py tests/test_gate.py
git commit -m "feat(v3): gate classifies responses into verdicts"
```

### Task 2: `is_blocked()` delegates to the gate

Keeps one source of truth. `detect.py` keeps the markers and `visible_text()` (the gate imports them), so the import inside the function avoids a cycle.

**Files:**
- Modify: `scraper/detect.py` (the `is_blocked` function)
- Test: existing `tests/test_detect.py` (no new tests; behaviour must not change)

- [ ] **Step 1: Replace `is_blocked` in `scraper/detect.py`**

```python
def is_blocked(status: int, html: str) -> bool:
    """True for anything the gate does not call OK. Kept for callers that only
    need yes/no; tiers use gate.classify() directly."""
    from scraper.gate import Verdict, classify  # local import: gate imports this module
    return classify(status, html)[0] is not Verdict.OK
```

- [ ] **Step 2: Run the detector tests**

Run: `python -m pytest tests/test_detect.py tests/test_gate.py -q`
Expected: all pass (every existing detector test plus the 19 gate tests)

- [ ] **Step 3: Commit**

```bash
git add scraper/detect.py
git commit -m "refactor(v3): is_blocked delegates to gate.classify"
```

### Task 3: `BlockedError` carries verdict, Retry-After and trace

**Files:**
- Modify: `scraper/result.py`
- Test: `tests/test_result.py`

- [ ] **Step 1: Write the failing test** (append to `tests/test_result.py`)

```python
from scraper.gate import Verdict
from scraper.result import BlockedError


def test_blocked_error_defaults():
    e = BlockedError("nope", status=403)
    assert e.verdict is None
    assert e.retry_after is None
    assert e.trace == []


def test_blocked_error_carries_verdict_and_retry_after():
    e = BlockedError("slow", status=429, verdict=Verdict.RATE_LIMITED, retry_after=7.0)
    assert e.verdict is Verdict.RATE_LIMITED
    assert e.retry_after == 7.0
```

- [ ] **Step 2: Run to verify it fails**

Run: `python -m pytest tests/test_result.py -q`
Expected: FAIL with `TypeError: BlockedError.__init__() got an unexpected keyword argument 'verdict'`

- [ ] **Step 3: Update `BlockedError` in `scraper/result.py`**

```python
class BlockedError(Exception):
    """Raised by a tier when the site refused it. `verdict` (a gate.Verdict, or
    None for 'generic block') tells the orchestrator which fix to apply;
    `retry_after` is seconds from a Retry-After header; `trace` is filled by the
    orchestrator when every tier failed."""

    def __init__(self, reason: str, status: int = 0, verdict=None, retry_after: float | None = None):
        super().__init__(reason)
        self.reason = reason
        self.status = status
        self.verdict = verdict
        self.retry_after = retry_after
        self.trace: list[dict] = []
```

- [ ] **Step 4: Run to verify it passes**

Run: `python -m pytest tests/test_result.py -q`
Expected: all pass

- [ ] **Step 5: Commit**

```bash
git add scraper/result.py tests/test_result.py
git commit -m "feat(v3): BlockedError carries verdict, retry_after, trace"
```

### Task 4: Tiers raise verdicts

**Files:**
- Modify: `scraper/tiers/tier1_stealth.py` (imports and the `is_blocked` branch of `fetch`); tier 0 inherits it
- Modify: `scraper/tiers/tier2_browser.py` (imports and the `is_blocked` branch of `fetch`)
- Test: `tests/tiers/test_tier1_stealth.py`, `tests/tiers/test_tier2_browser.py`

- [ ] **Step 1: Write the failing tests**

Append to `tests/tiers/test_tier1_stealth.py`:

```python
from scraper.gate import Verdict


@pytest.mark.asyncio
async def test_tier1_rate_limit_carries_verdict_and_retry_after():
    resp = FakeResp(429, "<html><body>slow down</body></html>")
    resp.headers["Retry-After"] = "7"
    with pytest.raises(BlockedError) as e:
        await StealthTier(fetch_fn=lambda url: resp).fetch("https://x.com")
    assert e.value.verdict is Verdict.RATE_LIMITED
    assert e.value.retry_after == 7.0


@pytest.mark.asyncio
async def test_tier1_challenge_verdict():
    html = "<html><head><title>Just a moment...</title></head></html>"
    with pytest.raises(BlockedError) as e:
        await StealthTier(fetch_fn=lambda url: FakeResp(403, html)).fetch("https://x.com")
    assert e.value.verdict is Verdict.CHALLENGE
    assert "tier1" in e.value.reason
```

Append to `tests/tiers/test_tier2_browser.py`:

```python
from scraper.gate import Verdict


@pytest.mark.asyncio
async def test_tier2_ip_block_verdict():
    html = '<html><body><span class="cf-error-code">1006</span> Access denied</body></html>'
    tier = BrowserTier(render_fn=lambda url: (403, html))
    with pytest.raises(BlockedError) as e:
        await tier.fetch("https://x.com")
    assert e.value.verdict is Verdict.BLOCKED_IP
```

- [ ] **Step 2: Run to verify they fail**

Run: `python -m pytest tests/tiers -q`
Expected: the 3 new tests FAIL (`verdict` is `None`)

- [ ] **Step 3: Update tier 1**

In `scraper/tiers/tier1_stealth.py`, replace the import line `from scraper.detect import is_blocked, is_binary` with:

```python
from scraper.detect import is_binary
from scraper.gate import Verdict, classify, header, parse_retry_after
```

and replace the block

```python
        if is_blocked(status, html):
            raise BlockedError(f"tier{self.tier} blocked (status={status})", status=status)
```

with:

```python
        verdict, why = classify(status, html)
        if verdict is not Verdict.OK:
            raise BlockedError(
                f"tier{self.tier} {verdict.value}: {why} (status={status})",
                status=status, verdict=verdict,
                retry_after=parse_retry_after(header(headers, "retry-after")),
            )
```

- [ ] **Step 4: Update tier 2**

In `scraper/tiers/tier2_browser.py`, replace `from scraper.detect import is_blocked` with:

```python
from scraper.gate import Verdict, classify
```

and replace

```python
        if is_blocked(status, html):
            raise BlockedError(f"tier2 blocked (status={status})", status=status)
```

with:

```python
        verdict, why = classify(status, html)
        if verdict is not Verdict.OK:
            raise BlockedError(f"tier2 {verdict.value}: {why} (status={status})",
                               status=status, verdict=verdict)
```

- [ ] **Step 5: Run the tier tests**

Run: `python -m pytest tests/tiers -q`
Expected: all pass, including the existing `test_tier0_escalates_on_challenge_page` (its reason still contains `tier0`)

- [ ] **Step 6: Commit**

```bash
git add scraper/tiers/tier1_stealth.py scraper/tiers/tier2_browser.py tests/tiers
git commit -m "feat(v3): tiers raise BlockedError with verdict and Retry-After"
```

### Task 5: Orchestrator acts on verdicts and records a trace

Behaviour:
- `RATE_LIMITED`: sleep `retry_after` (or `rate_limit_wait_s × 2^(n-1)`), retry the **same** tier, up to `rate_limit_retries` times, then escalate.
- `BLOCKED_IP`: free tiers share the same IP, so jump to the first tier with `tier >= 3` (paid tiers bring their own IPs); if none, give up.
- Everything else: next tier, as before.
- Every attempt appends `{"tier", "verdict", "reason", "seconds"}` to a trace; success puts it in `result.meta["trace"]`, failure in `BlockedError.trace`.

**Files:**
- Modify: `scraper/orchestrator.py` (imports, `Orchestrator.__init__`, `Orchestrator.scrape`; `_ordered` unchanged in this task)
- Test: `tests/test_orchestrator.py`

- [ ] **Step 1: Write the failing tests** (append to `tests/test_orchestrator.py`)

```python
from scraper.gate import Verdict


class ScriptedTier:
    """Fake tier: raises the scripted BlockedErrors in order, then succeeds."""
    def __init__(self, tier, errors=()):
        self.tier = tier
        self._errors = list(errors)
        self.calls = 0

    async def fetch(self, url):
        self.calls += 1
        if self._errors:
            raise self._errors.pop(0)
        return ScrapeResult(url=url, markdown="# ok", tier=self.tier, status=200)


def rl(retry_after=None):
    return BlockedError("rate limited", status=429, verdict=Verdict.RATE_LIMITED, retry_after=retry_after)


def recorder():
    sleeps = []

    async def sleep(seconds):
        sleeps.append(seconds)
    return sleeps, sleep


@pytest.mark.asyncio
async def test_rate_limit_waits_and_retries_same_tier():
    sleeps, sleep = recorder()
    t0, t1 = ScriptedTier(0, [rl(retry_after=7.0)]), ScriptedTier(1)
    r = await Orchestrator([t0, t1], sleep=sleep, rate_limit_retries=2).scrape("https://x.com")
    assert r.tier == 0
    assert t1.calls == 0
    assert sleeps == [7.0]


@pytest.mark.asyncio
async def test_rate_limit_without_retry_after_backs_off():
    sleeps, sleep = recorder()
    t0 = ScriptedTier(0, [rl(), rl()])
    r = await Orchestrator([t0], sleep=sleep, rate_limit_retries=2, rate_limit_wait_s=5.0).scrape("https://x.com")
    assert r.tier == 0
    assert sleeps == [5.0, 10.0]


@pytest.mark.asyncio
async def test_rate_limit_escalates_after_retries_run_out():
    sleeps, sleep = recorder()
    t0, t1 = ScriptedTier(0, [rl(), rl(), rl()]), ScriptedTier(1)
    r = await Orchestrator([t0, t1], sleep=sleep, rate_limit_retries=2, rate_limit_wait_s=1.0).scrape("https://x.com")
    assert r.tier == 1
    assert len(sleeps) == 2


@pytest.mark.asyncio
async def test_ip_block_skips_free_tiers_to_paid():
    ban = BlockedError("banned", status=403, verdict=Verdict.BLOCKED_IP)
    t0, t1, t2, t3 = ScriptedTier(0, [ban]), ScriptedTier(1), ScriptedTier(2), ScriptedTier(3)
    r = await Orchestrator([t0, t1, t2, t3]).scrape("https://x.com")
    assert r.tier == 3
    assert t1.calls == 0 and t2.calls == 0


@pytest.mark.asyncio
async def test_ip_block_without_paid_tier_gives_up():
    ban = BlockedError("banned", status=403, verdict=Verdict.BLOCKED_IP)
    t0, t1 = ScriptedTier(0, [ban]), ScriptedTier(1)
    with pytest.raises(BlockedError) as e:
        await Orchestrator([t0, t1]).scrape("https://x.com")
    assert t1.calls == 0
    assert e.value.verdict is Verdict.BLOCKED_IP


@pytest.mark.asyncio
async def test_trace_recorded_on_success():
    ch = BlockedError("challenge", status=403, verdict=Verdict.CHALLENGE)
    r = await Orchestrator([ScriptedTier(0, [ch]), ScriptedTier(1)]).scrape("https://x.com")
    assert [s["verdict"] for s in r.meta["trace"]] == ["challenge", "ok"]
    assert [s["tier"] for s in r.meta["trace"]] == [0, 1]
    assert all("seconds" in s and "reason" in s for s in r.meta["trace"])


@pytest.mark.asyncio
async def test_trace_attached_to_final_error():
    ch = BlockedError("challenge", status=403, verdict=Verdict.CHALLENGE)
    plain = BlockedError("no", status=403)
    with pytest.raises(BlockedError) as e:
        await Orchestrator([ScriptedTier(0, [ch]), ScriptedTier(1, [plain])]).scrape("https://x.com")
    assert [s["verdict"] for s in e.value.trace] == ["challenge", "blocked"]
```

- [ ] **Step 2: Run to verify they fail**

Run: `python -m pytest tests/test_orchestrator.py -q`
Expected: the 7 new tests FAIL (`unexpected keyword argument 'rate_limit_retries'` and missing `trace`)

- [ ] **Step 3: Replace the top of `scraper/orchestrator.py` and the `Orchestrator` class body except `_ordered`**

```python
import asyncio
import time

from scraper.gate import Verdict
from scraper.result import ScrapeResult, BlockedError
from scraper.ops.retry import with_retry

# Tiers 3 (Browser Use) and 4 (Firecrawl) bring their own IPs; tiers 0-2 share ours.
PAID_TIER_MIN = 3


class Orchestrator:
    """Runs a URL down an ordered list of tiers and acts on each failure's
    verdict (see scraper.gate):

    - RATE_LIMITED: wait (Retry-After or exponential backoff) and retry the same
      tier, up to rate_limit_retries times, then escalate.
    - BLOCKED_IP: the free tiers share one IP, so jump to the first paid tier.
    - anything else: next tier.

    Transient network errors are retried on the same tier (with_retry). A
    TierMemory, if given, picks the starting tier per domain and records the
    winner. Every attempt is recorded in a trace: result.meta["trace"] on
    success, BlockedError.trace when all tiers fail."""

    def __init__(self, tiers, memory=None, retry_attempts=1, sleep=None,
                 rate_limit_retries=2, rate_limit_wait_s=5.0, clock=None):
        self.tiers = tiers
        self.memory = memory
        self._retry_attempts = retry_attempts
        self._sleep = sleep
        self._rate_limit_retries = rate_limit_retries
        self._rate_limit_wait_s = rate_limit_wait_s
        self._clock = clock or time.monotonic
```

Keep the existing `_ordered` method unchanged, then replace `scrape` with:

```python
    def _step(self, tier, verdict, reason, started) -> dict:
        return {"tier": tier.tier, "verdict": verdict.value, "reason": reason,
                "seconds": round(self._clock() - started, 2)}

    async def scrape(self, url: str) -> ScrapeResult:
        tiers = list(self._ordered(url))
        attempts: list[int] = []
        trace: list[dict] = []
        last_error: BlockedError | None = None
        waits = 0
        i = 0
        while i < len(tiers):
            tier = tiers[i]
            attempts.append(tier.tier)
            started = self._clock()
            try:
                result = await with_retry(
                    lambda t=tier: t.fetch(url),
                    attempts=self._retry_attempts,
                    sleep=self._sleep,
                )
            except BlockedError as e:
                verdict = e.verdict or Verdict.BLOCKED
                trace.append(self._step(tier, verdict, e.reason, started))
                last_error = e
                if verdict is Verdict.RATE_LIMITED and waits < self._rate_limit_retries:
                    waits += 1
                    delay = e.retry_after if e.retry_after is not None \
                        else self._rate_limit_wait_s * 2 ** (waits - 1)
                    await (self._sleep or asyncio.sleep)(delay)
                    continue                      # same tier again
                waits = 0
                if verdict is Verdict.BLOCKED_IP:
                    i = next((j for j in range(i + 1, len(tiers))
                              if tiers[j].tier >= PAID_TIER_MIN), len(tiers))
                else:
                    i += 1
                continue
            if result.ok:
                trace.append(self._step(tier, Verdict.OK, "", started))
                result.meta["attempts"] = attempts
                result.meta["trace"] = trace
                if self.memory:
                    self.memory.record(url, result.tier)
                return result
            trace.append(self._step(tier, Verdict.INCOMPLETE, "empty result", started))
            last_error = BlockedError(f"tier{tier.tier} empty", status=result.status,
                                      verdict=Verdict.INCOMPLETE)
            waits = 0
            i += 1

        err = BlockedError(
            f"all tiers failed after {attempts}",
            status=last_error.status if last_error else 0,
            verdict=last_error.verdict if last_error else None,
        )
        err.trace = trace
        raise err
```

- [ ] **Step 4: Run the orchestrator tests**

Run: `python -m pytest tests/test_orchestrator.py -q`
Expected: all pass (existing tests use `BlockedError` without a verdict, which still escalates)

- [ ] **Step 5: Commit**

```bash
git add scraper/orchestrator.py tests/test_orchestrator.py
git commit -m "feat(v3): orchestrator acts on verdicts, waits on rate limits, records trace"
```

### Task 6: Config knobs wired into `build_orchestrator`

**Files:**
- Modify: `scraper/config.py` (two fields), `scraper/orchestrator.py` (`build_orchestrator` return line)
- Test: `tests/test_config.py`, `tests/test_orchestrator.py`

- [ ] **Step 1: Write the failing tests**

Append to `tests/test_config.py`:

```python
def test_rate_limit_defaults():
    s = Settings(_env_file=None)
    assert s.rate_limit_retries == 2
    assert s.rate_limit_wait_s == 5.0
```

Append to `tests/test_orchestrator.py`:

```python
def test_build_passes_rate_limit_settings():
    s = Settings(_env_file=None, rate_limit_retries=4, rate_limit_wait_s=1.5)
    orch = build_orchestrator(s)
    assert orch._rate_limit_retries == 4
    assert orch._rate_limit_wait_s == 1.5
```

- [ ] **Step 2: Run to verify they fail**

Run: `python -m pytest tests/test_config.py tests/test_orchestrator.py -q`
Expected: FAIL (`'Settings' object has no attribute 'rate_limit_retries'`)

- [ ] **Step 3: Add the settings** in `scraper/config.py`, after `retry_attempts`:

```python
    # 429 / Cloudflare 1015: wait and retry the same tier this many times before
    # escalating. Wait = Retry-After if sent, else rate_limit_wait_s * 2^(n-1).
    rate_limit_retries: int = 2
    rate_limit_wait_s: float = 5.0
```

- [ ] **Step 4: Pass them through** — in `build_orchestrator`, replace the final `return Orchestrator(...)` line with:

```python
    return Orchestrator(tiers, memory=memory, retry_attempts=settings.retry_attempts,
                        rate_limit_retries=settings.rate_limit_retries,
                        rate_limit_wait_s=settings.rate_limit_wait_s)
```

- [ ] **Step 5: Run the tests**

Run: `python -m pytest tests/test_config.py tests/test_orchestrator.py -q`
Expected: all pass

- [ ] **Step 6: Commit**

```bash
git add scraper/config.py scraper/orchestrator.py tests/test_config.py tests/test_orchestrator.py
git commit -m "feat(v3): rate-limit retry settings"
```

### Task 7: CLI prints the trace when every tier fails

**Files:**
- Modify: `scraper/cli.py` (the `except BlockedError` branch after `orch.scrape` in `main`)
- Test: `tests/test_cli.py`

- [ ] **Step 1: Write the failing test** (append to `tests/test_cli.py`)

```python
def test_cli_prints_trace_on_failure(monkeypatch, capsys):
    from scraper import cli
    from scraper.config import Settings
    from scraper.result import BlockedError

    class FailingOrch:
        async def scrape(self, url):
            err = BlockedError("all tiers failed after [0, 1]", status=403)
            err.trace = [
                {"tier": 0, "verdict": "challenge", "reason": "Cloudflare challenge page", "seconds": 1.2},
                {"tier": 1, "verdict": "blocked", "reason": "HTTP 403", "seconds": 14.0},
            ]
            raise err

    monkeypatch.setattr(cli, "build_orchestrator", lambda s: FailingOrch())
    rc = cli.main(["https://x.com"], settings=Settings(_env_file=None))
    err = capsys.readouterr().err
    assert rc == 1
    assert "tier 0: challenge - Cloudflare challenge page (1.2s)" in err
    assert "tier 1: blocked - HTTP 403 (14.0s)" in err
```

- [ ] **Step 2: Run to verify it fails**

Run: `python -m pytest tests/test_cli.py -q`
Expected: FAIL (trace lines not in stderr)

- [ ] **Step 3: Update the branch in `main`**

Replace:

```python
    except BlockedError as e:
        print(f"All tiers failed: {e} (status={e.status})", file=sys.stderr)
        return 1
```

(the one right after `result = asyncio.run(orch.scrape(args.url))`) with:

```python
    except BlockedError as e:
        print(f"All tiers failed: {e} (status={e.status})", file=sys.stderr)
        for step in e.trace:
            print(f"  tier {step['tier']}: {step['verdict']} - {step['reason']} "
                  f"({step['seconds']}s)", file=sys.stderr)
        return 1
```

- [ ] **Step 4: Run the full suite**

Run: `python -m pytest -q`
Expected: all pass

- [ ] **Step 5: Commit**

```bash
git add scraper/cli.py tests/test_cli.py
git commit -m "feat(v3): CLI shows which layer stopped each tier"
```

### Task 8: Document phase 1 and check it live

**Files:**
- Modify: `README.md` (new section after "## Tiers")

- [ ] **Step 1: Add this section to `README.md`** after the Tiers list:

```markdown
## How failures are handled (v3)

Every response is classified by `scraper/gate.py`:

| Verdict | Example | What the ladder does |
|---|---|---|
| ok | real page | return it |
| incomplete | JS shell, under 100 visible chars | next tier (tier 0 first tries embedded JSON) |
| challenge | "Just a moment", `cf_chl_opt` | next tier (a browser tier) |
| rate_limited | HTTP 429, Cloudflare 1015 | wait (Retry-After or 5 s, 10 s, ...), retry the same tier, up to `SCRAPER_RATE_LIMIT_RETRIES` times |
| blocked_ip | Cloudflare 1005–1009 | skip the free tiers (same IP) and go to tier 3/4 if enabled |
| blocked | 403, 1010, 1020 | next tier |

When every tier fails, the CLI prints one line per attempt: tier, verdict, reason, seconds.
```

- [ ] **Step 2: Live check (free tiers only)**

```bash
SCRAPER_ENABLE_AGENT=false SCRAPER_ENABLE_API=false \
  python -m scraper https://www.scrapingcourse.com/cloudflare-challenge --format json \
  | python -c "import sys,json;d=json.load(sys.stdin);print([ (s['tier'],s['verdict']) for s in d['meta']['trace']])"
```

Expected: `[(0, 'challenge'), (1, 'ok')]`

- [ ] **Step 3: Commit**

```bash
git add README.md
git commit -m "docs(v3): document verdicts and rate-limit handling"
```

---

# Phase 2: Embedded data and pinned tiers

### Task 9: `extract_embedded()` and `embedded_to_markdown()`

Rescues only on app data (`__NEXT_DATA__`, `__NUXT_DATA__`, `window.__INITIAL_STATE__`). JSON-LD is included when present but does not rescue a page on its own, because many shells carry only a generic Organization/WebSite block.

**Files:**
- Modify: `scraper/parse.py` (add imports and two functions at the end)
- Test: `tests/test_parse.py`

- [ ] **Step 1: Write the failing tests** (append to `tests/test_parse.py`)

```python
from scraper.parse import extract_embedded, embedded_to_markdown

NEXT_SHELL = ('<html><body><div id="__next"></div>'
              '<script id="__NEXT_DATA__" type="application/json">'
              '{"props":{"pageProps":{"title":"Hut list","huts":[{"name":"Konkordia"}]}}}'
              '</script></body></html>')


def test_extracts_next_data():
    data = extract_embedded(NEXT_SHELL)
    assert data["next_data"]["props"]["pageProps"]["huts"][0]["name"] == "Konkordia"


def test_extracts_nuxt_data():
    html = '<script type="application/json" id="__NUXT_DATA__">[{"state":1},"hello"]</script>'
    assert extract_embedded(html)["nuxt_data"] == [{"state": 1}, "hello"]


def test_extracts_initial_state():
    html = '<script>window.__INITIAL_STATE__ = {"items": [1, 2]}; window.x = 1;</script>'
    assert extract_embedded(html)["initial_state"] == {"items": [1, 2]}


def test_extracts_json_ld_list():
    html = ('<script type="application/ld+json">{"@type":"Organization","name":"A"}</script>'
            '<script type="application/ld+json">{"@type":"Product","name":"B"}</script>')
    assert [d["name"] for d in extract_embedded(html)["json_ld"]] == ["A", "B"]


def test_invalid_json_is_skipped():
    html = '<script id="__NEXT_DATA__" type="application/json">{not json</script>'
    assert extract_embedded(html) is None


def test_nothing_embedded_returns_none():
    assert extract_embedded("<html><body><p>plain</p></body></html>") is None


def test_embedded_to_markdown_fences_json():
    md = embedded_to_markdown({"next_data": {"a": 1}})
    assert md.startswith("# Embedded page data")
    assert '"a": 1' in md and "```json" in md
```

- [ ] **Step 2: Run to verify they fail**

Run: `python -m pytest tests/test_parse.py -q`
Expected: FAIL with `ImportError: cannot import name 'extract_embedded'`

- [ ] **Step 3: Add to `scraper/parse.py`**

Add to the imports at the top:

```python
import json
import re
```

Append at the end of the file:

```python
_NEXT_DATA = re.compile(r'<script[^>]*\bid="__NEXT_DATA__"[^>]*>(.*?)</script>', re.S | re.I)
_NUXT_DATA = re.compile(r'<script[^>]*\bid="__NUXT_DATA__"[^>]*>(.*?)</script>', re.S | re.I)
_JSON_LD = re.compile(r'<script[^>]*type="application/ld\+json"[^>]*>(.*?)</script>', re.S | re.I)
_INITIAL_STATE = re.compile(r'window\.__INITIAL_STATE__\s*=\s*')

# Keys that carry an app's real page data; JSON-LD alone does not count.
APP_DATA_KEYS = ("next_data", "nuxt_data", "initial_state")


def _json_or_none(text: str):
    try:
        return json.loads(text)
    except ValueError:
        return None


def extract_embedded(html: str) -> dict | None:
    """Data that JS frameworks ship inside the HTML: Next.js __NEXT_DATA__,
    Nuxt 3 __NUXT_DATA__, window.__INITIAL_STATE__, and JSON-LD blocks.
    Returns only the keys found, or None if nothing parsed."""
    found: dict = {}
    for key, rx in (("next_data", _NEXT_DATA), ("nuxt_data", _NUXT_DATA)):
        m = rx.search(html)
        if m:
            data = _json_or_none(m.group(1).strip())
            if data is not None:
                found[key] = data
    ld = [d for d in (_json_or_none(m.group(1).strip()) for m in _JSON_LD.finditer(html))
          if d is not None]
    if ld:
        found["json_ld"] = ld
    m = _INITIAL_STATE.search(html)
    if m:
        try:
            found["initial_state"], _ = json.JSONDecoder().raw_decode(html, m.end())
        except ValueError:
            pass
    return found or None


def embedded_to_markdown(data: dict) -> str:
    return ("# Embedded page data\n\n```json\n"
            + json.dumps(data, indent=2, ensure_ascii=False) + "\n```\n")
```

- [ ] **Step 4: Run to verify they pass**

Run: `python -m pytest tests/test_parse.py -q`
Expected: all pass

- [ ] **Step 5: Commit**

```bash
git add scraper/parse.py tests/test_parse.py
git commit -m "feat(v3): extract embedded framework data from HTML"
```

### Task 10: Tier 0 rescues JS shells with embedded data

A hook on tier 1 (`_on_incomplete`, default: no rescue) that tier 0 overrides. Tier 1 is a browser, so its INCOMPLETE pages already ran their JS and are not rescued.

**Files:**
- Modify: `scraper/tiers/tier1_stealth.py` (add the hook; call it before raising)
- Modify: `scraper/tiers/tier0_http.py` (override the hook)
- Test: `tests/tiers/test_tier0_http.py`

- [ ] **Step 1: Write the failing tests** (append to `tests/tiers/test_tier0_http.py`)

```python
NEXT_SHELL = ('<html><body><div id="__next"></div>'
              '<script id="__NEXT_DATA__" type="application/json">'
              '{"props":{"pageProps":{"title":"Hut list"}}}</script></body></html>')


@pytest.mark.asyncio
async def test_tier0_returns_embedded_data_for_js_shell():
    r = await HttpTier(fetch_fn=lambda url: FakeResp(200, NEXT_SHELL)).fetch("https://x.com")
    assert r.tier == 0
    assert r.meta["source"] == "embedded"
    assert r.json["next_data"]["props"]["pageProps"]["title"] == "Hut list"
    assert r.ok


@pytest.mark.asyncio
async def test_tier0_json_ld_alone_does_not_rescue():
    shell = ('<html><body><div id=root></div><script type="application/ld+json">'
             '{"@type":"Organization","name":"A"}</script></body></html>')
    with pytest.raises(BlockedError):
        await HttpTier(fetch_fn=lambda url: FakeResp(200, shell)).fetch("https://x.com")
```

- [ ] **Step 2: Run to verify they fail**

Run: `python -m pytest tests/tiers/test_tier0_http.py -q`
Expected: `test_tier0_returns_embedded_data_for_js_shell` FAILS with `BlockedError: tier0 incomplete`

- [ ] **Step 3: Add the hook to tier 1**

In `scraper/tiers/tier1_stealth.py`, add this method to `StealthTier` (after `_real_fetch`):

```python
    def _on_incomplete(self, url: str, status: int, html: str) -> ScrapeResult | None:
        """Chance to salvage an INCOMPLETE page before escalating. Browser tiers
        already ran the page's JS, so the default is no rescue; tier 0 overrides."""
        return None
```

and in `fetch`, directly after `verdict, why = classify(status, html)`, insert:

```python
        if verdict is Verdict.INCOMPLETE:
            rescued = self._on_incomplete(url, status, html)
            if rescued is not None:
                return rescued
```

- [ ] **Step 4: Override it in tier 0**

In `scraper/tiers/tier0_http.py`, add the imports:

```python
from scraper.parse import APP_DATA_KEYS, embedded_to_markdown, extract_embedded
from scraper.result import ScrapeResult
```

and add this method to `HttpTier`:

```python
    def _on_incomplete(self, url: str, status: int, html: str) -> ScrapeResult | None:
        # JS-rendered shells often ship their data in the HTML; read it instead
        # of starting a browser. JSON-LD alone is too generic to count.
        data = extract_embedded(html)
        if not data or not any(k in data for k in APP_DATA_KEYS):
            return None
        return ScrapeResult(url=url, markdown=embedded_to_markdown(data), tier=self.tier,
                            status=status, json=data, html=html, meta={"source": "embedded"})
```

- [ ] **Step 5: Run the tier tests**

Run: `python -m pytest tests/tiers -q`
Expected: all pass

- [ ] **Step 6: Commit**

```bash
git add scraper/tiers/tier1_stealth.py scraper/tiers/tier0_http.py tests/tiers/test_tier0_http.py
git commit -m "feat(v3): tier 0 answers JS shells from embedded data"
```

### Task 11: Pinned starting tier per site (`SCRAPER_PINS`)

Fixes sites where tier 0 returns only part of the page (Reddit returns the post without comments). `SCRAPER_PINS="reddit.com=1,uxdesign.cc=1"` starts those sites at tier 1. A pin matches the domain and its subdomains, and overrides memory and re-probe.

**Files:**
- Modify: `scraper/config.py` (field + validator), `scraper/orchestrator.py` (import, `__init__`, `_pinned`, `_ordered`, `build_orchestrator`)
- Test: `tests/test_config.py`, `tests/test_orchestrator.py`

- [ ] **Step 1: Write the failing tests**

Append to `tests/test_config.py`:

```python
def test_pins_parse_from_env(monkeypatch):
    monkeypatch.setenv("SCRAPER_PINS", "Reddit.com=1, uxdesign.cc=2")
    s = Settings(_env_file=None)
    assert s.pins == {"reddit.com": 1, "uxdesign.cc": 2}


def test_pins_default_empty():
    assert Settings(_env_file=None).pins == {}
```

Append to `tests/test_orchestrator.py`:

```python
@pytest.mark.asyncio
async def test_pin_skips_cheaper_tiers_including_subdomains():
    t0, t1 = ScriptedTier(0), ScriptedTier(1)
    orch = Orchestrator([t0, t1], pins={"reddit.com": 1})
    r = await orch.scrape("https://www.reddit.com/r/x")
    assert r.tier == 1
    assert t0.calls == 0


@pytest.mark.asyncio
async def test_pin_does_not_match_other_domains():
    t0, t1 = ScriptedTier(0), ScriptedTier(1)
    r = await Orchestrator([t0, t1], pins={"reddit.com": 1}).scrape("https://notreddit.com/")
    assert r.tier == 0


@pytest.mark.asyncio
async def test_pin_overrides_memory():
    mem = TierMemory()
    mem.record("https://www.reddit.com/a", 0)
    t0, t1 = ScriptedTier(0), ScriptedTier(1)
    r = await Orchestrator([t0, t1], memory=mem, pins={"reddit.com": 1}).scrape("https://www.reddit.com/b")
    assert r.tier == 1


def test_build_passes_pins():
    s = Settings(_env_file=None, pins={"reddit.com": 1})
    assert build_orchestrator(s)._pins == {"reddit.com": 1}
```

- [ ] **Step 2: Run to verify they fail**

Run: `python -m pytest tests/test_config.py tests/test_orchestrator.py -q`
Expected: FAIL (`no attribute 'pins'`, `unexpected keyword argument 'pins'`)

- [ ] **Step 3: Add the setting** in `scraper/config.py`, after `proxies`:

```python
    # Per-site starting tier, e.g. SCRAPER_PINS="reddit.com=1,uxdesign.cc=1".
    # Matches the domain and its subdomains; overrides tier memory.
    pins: Annotated[dict[str, int], NoDecode] = {}
```

and the validator, after `_split_proxies`:

```python
    @field_validator("pins", mode="before")
    @classmethod
    def _split_pins(cls, v):
        if isinstance(v, str):
            out = {}
            for part in v.split(","):
                if "=" in part:
                    domain, tier = part.split("=", 1)
                    out[domain.strip().lower()] = int(tier)
            return out
        return v
```

- [ ] **Step 4: Use pins in the orchestrator**

In `scraper/orchestrator.py`, add `from urllib.parse import urlparse` to the imports. Change the `__init__` signature to add `pins=None` at the end and add `self._pins = dict(pins or {})` to its body. Add this method above `_ordered`:

```python
    def _pinned(self, url: str) -> int | None:
        host = urlparse(url).netloc.lower()
        for domain, tier in self._pins.items():
            if host == domain or host.endswith("." + domain):
                return tier
        return None
```

and make it the first thing `_ordered` checks:

```python
    def _ordered(self, url: str):
        pin = self._pinned(url)
        if pin is not None:
            return [t for t in self.tiers if t.tier >= pin]
        if not self.memory:
            return self.tiers
        if self.memory.should_reprobe():
            return self.tiers            # forced cheap-first re-probe -> downgrades memory
        remembered = self.memory.get(url)
        if remembered is None:
            return self.tiers
        preferred = [t for t in self.tiers if t.tier == remembered]
        rest = [t for t in self.tiers if t.tier != remembered]
        return preferred + rest
```

In `build_orchestrator`, extend the return statement:

```python
    return Orchestrator(tiers, memory=memory, retry_attempts=settings.retry_attempts,
                        rate_limit_retries=settings.rate_limit_retries,
                        rate_limit_wait_s=settings.rate_limit_wait_s,
                        pins=settings.pins)
```

- [ ] **Step 5: Run the full suite**

Run: `python -m pytest -q`
Expected: all pass

- [ ] **Step 6: Commit**

```bash
git add scraper/config.py scraper/orchestrator.py tests/test_config.py tests/test_orchestrator.py
git commit -m "feat(v3): pin a starting tier per site with SCRAPER_PINS"
```

### Task 12: Document phase 2 and check it live

**Files:**
- Modify: `README.md` (configure section), `docs/1-getting-started/install.md` (`.env` template in section 5)

- [ ] **Step 1: Add to the README's ops/crawl options block:**

```
    SCRAPER_PINS=reddit.com=1,uxdesign.cc=1    # start these sites at tier 1 (full JS content)
    SCRAPER_RATE_LIMIT_RETRIES=2               # waits on 429/1015 before escalating
    SCRAPER_RATE_LIMIT_WAIT_S=5                # first wait when no Retry-After is sent
```

and one sentence under the verdict table: "Tier 0 answers JavaScript-rendered pages from embedded framework data (`__NEXT_DATA__`, `__NUXT_DATA__`, `window.__INITIAL_STATE__`) when present; the result has `meta.source = "embedded"` and the data in `json`."

- [ ] **Step 2: Add the same three variables to the `.env` template in `docs/1-getting-started/install.md` section 5.**

- [ ] **Step 3: Live checks**

```bash
SCRAPER_ENABLE_AGENT=false SCRAPER_ENABLE_API=false SCRAPER_PINS=reddit.com=1 \
  python -m scraper "https://www.reddit.com/r/TechSEO/comments/1kaimt2/crawling_a_site_behind_cloudflare_with_screaming/" --format json \
  | python -c "import sys,json;d=json.load(sys.stdin);print(d['tier'], len(d['markdown']))"
```

Expected: tier `1` and roughly 30,000 characters (comments included), against about 2,400 from tier 0.

- [ ] **Step 4: Full suite and commit**

```bash
python -m pytest -q
git add README.md docs/1-getting-started/install.md
git commit -m "docs(v3): pins, rate-limit settings, embedded data"
```

- [ ] **Step 5: Merge** (repo convention: `--no-ff` merge commit)

```bash
git switch main
git merge --no-ff feat/v3-phase1-2 -m "Merge v3 phases 1-2: verdicts, rate-limit waits, embedded data, pins"
```

---

# Phases 3–6: scope for their own plans

Each depends on behaviour that should be checked live first, so each gets its own plan after phases 1–2 land. Design reference: `docs/2-versions/v3-layer-aware-ladder/design.md` §4.

| Phase | Scope | Verify first |
|---|---|---|
| 3 | `DomainProfile` replacing `TierMemory` (migrate `.scraper_memory.json`), sticky proxy per site, `locale`/`timezone_id` matched to the proxy country, BLOCKED_IP rotates the site's proxy once before paid tiers, `SCRAPER_MAX_SPEND_USD` budget | Which proxy provider; how it encodes sticky sessions and country in the username |
| 4 | Session store: one `AsyncStealthySession` per site during `--crawl`, persistent `user_data_dir` under `storage/profiles/<domain>/`, optional `cf_clearance` hand-off to tier 0 | That Scrapling's session keeps cookies across fetches; which `impersonate` target matches the Patchright Chromium version |
| 5 | Tier 2 as `StealthyFetcher(real_chrome=True)`; XHR capture via `page_setup`; `ops/discover.py` (feeds, sitemaps, `--discover`, `--wayback`) | Google Chrome installed (`docs/1-getting-started/install.md` §4); benchmark baseline from phase 6 |
| 6 | `bench/targets.csv`, `python -m scraper.bench`, saved real-page fixtures in `tests/fixtures/` | None; can start any time and is useful before phase 5 |

## Self-review notes

- Spec coverage (design §3, §4.1 pins, §4.3 tier 0 embedded data, §4.4 rate limits, §4.8 trace): Tasks 1–12. BLOCKED_SIG from the design is folded into `BLOCKED` (both mean "next tier"); SUSPECT is deferred to phase 5 with link-following, as the design notes the crawler does not follow links yet.
- Names used across tasks: `Verdict`, `classify`, `cloudflare_error_code`, `header`, `parse_retry_after` (Task 1); `BlockedError(verdict=, retry_after=)`, `.trace` (Task 3); `Orchestrator(rate_limit_retries=, rate_limit_wait_s=, clock=, pins=)`, `_pins`, `_pinned` (Tasks 5, 11); `extract_embedded`, `embedded_to_markdown`, `APP_DATA_KEYS` (Task 9); `_on_incomplete` (Task 10).
