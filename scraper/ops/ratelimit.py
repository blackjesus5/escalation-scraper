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
        last = self._last.get(domain)
        if last is not None:
            elapsed = self._clock() - last
            if elapsed < self._interval:
                await self._sleep(self._interval - elapsed)
        # record the time the slot is granted (post-wait)
        self._last[domain] = self._clock()
