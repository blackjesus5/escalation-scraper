import asyncio
import contextlib
import inspect
import json
import os

from scraper.result import ScrapeResult, BlockedError
from scraper.detect import is_binary
from scraper.gate import Verdict, classify, header, parse_retry_after
from scraper.ops.proxies import site_key
from scraper.parse import html_to_markdown, bytes_to_markdown


MAX_XHR = 20                   # captured JSON responses kept per page
MAX_XHR_BYTES = 1_000_000      # skip larger bodies (keeps --format json output sane)


def _json_xhr(resp) -> list[dict]:
    out = []
    for x in getattr(resp, "captured_xhr", None) or []:
        headers = getattr(x, "headers", None) or {}
        body = getattr(x, "body", b"") or b""
        if "json" not in headers.get("content-type", "") or len(body) > MAX_XHR_BYTES:
            continue
        try:
            data = json.loads(body)
        except ValueError:
            continue
        out.append({"url": x.url, "status": x.status, "json": data})
        if len(out) == MAX_XHR:
            break
    return out


class StealthTier:
    """Tier 1: Scrapling StealthyFetcher, a stealth-patched headless Chromium.
    Runs JS and solves Cloudflare interstitial/Turnstile challenges
    (solve_cloudflare). Cheapest tier that launches a browser."""

    tier = 1
    direct_on_challenge = True   # retry once without the proxy if a challenge fails through it
    runs_js = True               # a browser: "enable JavaScript" notices are not a shell sign

    def __init__(self, fetch_fn=None, convert_bytes_fn=None, proxy_pool=None,
                 profile_dir=None, capture_xhr=False):
        # fetch_fn injectable for tests; real default wired lazily to avoid
        # importing scrapling at module load.
        self._fetch_fn = fetch_fn
        # convert_bytes_fn injectable so tests can stay offline; defaults to the
        # markitdown-backed converter.
        self._convert_bytes_fn = convert_bytes_fn or bytes_to_markdown
        # optional round-robin ProxyPool; when set, each fetch draws the next proxy.
        self._proxy_pool = proxy_pool
        # Persistent browser profile per site (<profile_dir>/<site>/): cookies such
        # as cf_clearance survive between pages and runs, so a solved challenge is
        # not solved again (170 s -> 5 s measured). None = fresh profile each fetch.
        self._profile_dir = profile_dir or None
        self._profile_locks: dict[str, asyncio.Lock] = {}
        # Record the JSON the page loads over XHR/fetch into result.meta["xhr"]:
        # often the cleanest copy of the data a JS page renders.
        self._capture_xhr = capture_xhr

    @staticmethod
    def _fetch_kwargs(proxy=None, locale=None, timezone_id=None, user_data_dir=None,
                      capture_xhr=None) -> dict:
        # solve_cloudflare: Scrapling waits out / clicks the Cloudflare
        # interstitial and Turnstile before returning the page.
        kwargs = {"solve_cloudflare": True}
        # locale/timezone_id match the proxy's country (see ops/proxies.py).
        for k, v in (("proxy", proxy), ("locale", locale), ("timezone_id", timezone_id),
                     ("user_data_dir", user_data_dir), ("capture_xhr", capture_xhr)):
            if v:
                kwargs[k] = v
        return kwargs

    def _real_fetch(self, url: str, **ident):
        from scrapling.fetchers import StealthyFetcher
        # async_fetch is a classmethod — no instantiation. The sync .fetch() drives
        # Playwright's sync API, which raises inside a running asyncio loop, so use
        # the async variant here. Returns a Response exposing .status, .headers
        # (dict), .html_content, .css(), .get_all_text(). Returns a coroutine that
        # fetch() awaits below.
        return StealthyFetcher.async_fetch(url, **self._fetch_kwargs(**ident))

    def _on_incomplete(self, url: str, status: int, html: str) -> ScrapeResult | None:
        """Chance to salvage an INCOMPLETE page before escalating. Browser tiers
        already ran the page's JS, so the default is no rescue; tier 0 overrides."""
        return None

    @staticmethod
    async def _call(fetch_fn, url: str, ident: dict):
        resp = fetch_fn(url, **ident)
        return await resp if inspect.isawaitable(resp) else resp

    async def fetch(self, url: str) -> ScrapeResult:
        fetch_fn = self._fetch_fn or self._real_fetch
        # The site's sticky proxy (+ locale/timezone); nothing extra without a
        # pool, so single-arg fakes and the direct path keep working.
        ident = self._proxy_pool.identity(url) if self._proxy_pool is not None else {}
        lock = contextlib.nullcontext()
        if self._profile_dir is not None:
            site = site_key(url)
            ident["user_data_dir"] = os.path.join(self._profile_dir, site)
            # Chromium refuses to open one profile twice, so same-site fetches queue.
            lock = self._profile_locks.setdefault(site, asyncio.Lock())
        if self._capture_xhr:
            ident["capture_xhr"] = r".*"    # Scrapling: regex on URL, XHR/fetch requests only
        meta = {}
        async with lock:
            # A free datacenter proxy can fail a challenge that passes from our own
            # IP (measured: either a challenge verdict or the solve leaving the page
            # mid-navigation), so a browser tier tries once more without the proxy.
            fallback = self.direct_on_challenge and "proxy" in ident
            try:
                resp = await self._call(fetch_fn, url, ident)
                failed = fallback and classify(
                    getattr(resp, "status", 200),
                    getattr(resp, "html_content", "") or "")[0] is Verdict.CHALLENGE
                why_direct = "challenge"
            except Exception:
                if not fallback:
                    raise
                failed, why_direct = True, "error"
            if failed:
                direct = {k: v for k, v in ident.items() if k not in ("proxy", "locale", "timezone_id")}
                resp = await self._call(fetch_fn, url, direct)
                meta["proxy"] = f"skipped after {why_direct}"
        html = getattr(resp, "html_content", "") or ""
        status = getattr(resp, "status", 200)
        headers = getattr(resp, "headers", None) or {}
        ct = headers.get("content-type", "")

        if is_binary(ct, url):
            # convert the raw document bytes to Markdown so tier 1 returns a
            # usable result instead of forcing escalation.
            raw = getattr(resp, "body", None)
            if raw:
                md = self._convert_bytes_fn(raw, url)
                return ScrapeResult(url=url, markdown=md, tier=self.tier,
                                    status=status,
                                    meta={"binary": True, "content_type": ct})
            # no bytes available: keep the empty-marker behavior so the
            # orchestrator escalates rather than crashing.
            return ScrapeResult(url=url, markdown="", tier=self.tier,
                                status=status, meta={"binary": True, "content_type": ct})

        verdict, why = classify(status, html, ran_js=self.runs_js)
        if verdict is Verdict.INCOMPLETE:
            rescued = self._on_incomplete(url, status, html)
            if rescued is not None:
                return rescued
        if verdict is not Verdict.OK:
            raise BlockedError(
                f"tier{self.tier} {verdict.value}: {why} (status={status})",
                status=status, verdict=verdict,
                retry_after=parse_retry_after(header(headers, "retry-after")),
            )

        if self._capture_xhr:
            meta["xhr"] = _json_xhr(resp)
        return ScrapeResult(url=url, markdown=html_to_markdown(html),
                            tier=self.tier, status=status, html=html, meta=meta)
