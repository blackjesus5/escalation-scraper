import asyncio
import time
from urllib.parse import urlparse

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
                 rate_limit_retries=2, rate_limit_wait_s=5.0, clock=None, pins=None,
                 proxy_pool=None, max_spend_usd=None, fallback=None):
        self.tiers = tiers
        self.memory = memory
        self._retry_attempts = retry_attempts
        self._sleep = sleep
        self._rate_limit_retries = rate_limit_retries
        self._rate_limit_wait_s = rate_limit_wait_s
        self._clock = clock or time.monotonic
        self._pins = dict(pins or {})
        self._proxy_pool = proxy_pool
        # Paid spend across every scrape of this orchestrator (one run or crawl).
        # None = no limit. Each paid attempt is charged its worst-case cost.
        self._max_spend_usd = max_spend_usd
        self.spent_usd = 0.0
        # async url -> ScrapeResult | None, tried once when every tier failed
        # (the Wayback Machine, see ops/discover.py).
        self._fallback = fallback

    def _pinned(self, url: str) -> int | None:
        host = urlparse(url).hostname or ""
        for domain, tier in self._pins.items():
            if host == domain or host.endswith("." + domain):
                return tier
        return None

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

    def _step(self, tier, verdict, reason, started) -> dict:
        return {"tier": tier.tier, "verdict": verdict.value, "reason": reason,
                "seconds": round(self._clock() - started, 2)}

    async def scrape(self, url: str) -> ScrapeResult:
        tiers = list(self._ordered(url))
        attempts: list[int] = []
        trace: list[dict] = []
        last_error: BlockedError | None = None
        waits = 0
        rotated = False
        i = 0
        while i < len(tiers):
            tier = tiers[i]
            started = self._clock()
            cost = getattr(tier, "cost_usd", 0.0)
            if cost and self._max_spend_usd is not None \
                    and self.spent_usd + cost > self._max_spend_usd:
                trace.append({"tier": tier.tier, "verdict": "skipped", "seconds": 0.0,
                              "reason": f"spend budget: ${self.spent_usd:.2f} of "
                                        f"${self._max_spend_usd:.2f} used"})
                i += 1
                continue
            attempts.append(tier.tier)
            self.spent_usd += cost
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
                if verdict is Verdict.BLOCKED_IP and tier.tier < PAID_TIER_MIN \
                        and not rotated and self._proxy_pool is not None \
                        and self._proxy_pool.rotate(url):
                    rotated = True                # new IP for this site, same tier once
                    continue
                if verdict is Verdict.BLOCKED_IP:
                    i = next((j for j in range(i + 1, len(tiers))
                              if tiers[j].tier >= PAID_TIER_MIN), len(tiers))
                else:
                    i += 1
                continue
            except Exception as e:
                # Network/library failure left after with_retry (e.g. a curl timeout
                # through a dead proxy): this tier failed, the next one may not.
                reason = f"{type(e).__name__}: {e}"[:200]
                trace.append({"tier": tier.tier, "verdict": "error", "reason": reason,
                              "seconds": round(self._clock() - started, 2)})
                last_error = BlockedError(f"tier{tier.tier} error: {reason}")
                waits = 0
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

        if self._fallback is not None:
            started = self._clock()
            archived = await self._fallback(url)
            step = {"tier": "wayback", "verdict": "ok" if archived else "failed",
                    "reason": "" if archived else "no usable snapshot",
                    "seconds": round(self._clock() - started, 2)}
            trace.append(step)
            if archived is not None:
                archived.meta.update(attempts=attempts, trace=trace)
                return archived

        err = BlockedError(
            f"all tiers failed after {attempts}",
            status=last_error.status if last_error else 0,
            verdict=last_error.verdict if last_error else None,
        )
        err.trace = trace
        raise err


def build_orchestrator(settings) -> "Orchestrator":
    import os
    from scraper.tiers.tier0_http import HttpTier
    from scraper.tiers.tier1_stealth import StealthTier
    from scraper.tiers.tier2_browser import BrowserTier
    from scraper.tiers.tier3_agent import AgentTier
    from scraper.tiers.tier4_api import ApiTier
    from scraper.ops.proxies import ProxyPool
    from scraper.ops.discover import wayback_fetch

    tiers = []
    pool = ProxyPool(settings.proxies) if settings.proxies else None
    if settings.enable_http:
        tiers.append(HttpTier(proxy_pool=pool))
    if settings.enable_stealth:
        tiers.append(StealthTier(proxy_pool=pool, profile_dir=settings.profile_dir,
                                 capture_xhr=settings.capture_xhr))
    if settings.enable_browser:
        # Chrome and Chromium profiles don't mix: tier 2 keeps its own folder.
        chrome_dir = os.path.join(settings.profile_dir, "chrome") if settings.profile_dir else ""
        tiers.append(BrowserTier(proxy_pool=pool, profile_dir=chrome_dir,
                                 capture_xhr=settings.capture_xhr))
    if settings.agent_usable:
        # browser-use reads this from the environment at run time.
        os.environ["BROWSER_USE_API_KEY"] = settings.browser_use_api_key
        tiers.append(AgentTier(
            api_key=settings.browser_use_api_key,
            profile_id=settings.agent_profile_id,
            proxy_country=settings.agent_proxy_country,
            workspace_id=settings.agent_workspace_id,
            cache_script=settings.agent_cache_script,
        ))
    if settings.api_usable:
        tiers.append(ApiTier(api_key=settings.firecrawl_api_key))
    from scraper.memory import TierMemory
    memory = TierMemory(path=".scraper_memory.json", reprobe_rate=settings.reprobe_rate)
    return Orchestrator(tiers, memory=memory, retry_attempts=settings.retry_attempts,
                        rate_limit_retries=settings.rate_limit_retries,
                        rate_limit_wait_s=settings.rate_limit_wait_s,
                        pins=settings.pins, proxy_pool=pool,
                        max_spend_usd=settings.max_spend_usd,
                        fallback=wayback_fetch if settings.wayback else None)
