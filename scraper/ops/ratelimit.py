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

    async def acquire(self, domain: str, interval: float | None = None) -> None:
        # interval override lets the caller enforce a larger per-domain gap
        # (e.g. a robots.txt Crawl-delay) for this request only.
        effective = self._interval if interval is None else max(self._interval, interval)
        last = self._last.get(domain)
        if last is not None:
            elapsed = self._clock() - last
            if elapsed < effective:
                await self._sleep(effective - elapsed)
        # record the time the slot is granted (post-wait)
        self._last[domain] = self._clock()
