import asyncio

# Transient = a temporary network glitch, not the site refusing us. Worth retrying
# the SAME tier. (BlockedError is deliberately absent: a block means escalate, not retry.)
TRANSIENT_ERRORS = (asyncio.TimeoutError, ConnectionError, OSError)


async def with_retry(make_coro, *, attempts=3, base_delay=1.0, sleep=None,
                     transient=TRANSIENT_ERRORS):
    """Call make_coro() (which returns a fresh awaitable) up to `attempts` times,
    retrying only on transient network errors with exponential backoff
    (base_delay, 2x, 4x, ...). Non-transient exceptions propagate immediately so
    the orchestrator can escalate them. sleep injectable for deterministic tests."""
    sleep = sleep or asyncio.sleep
    last = None
    for i in range(attempts):
        try:
            return await make_coro()
        except transient as e:
            last = e
            if i < attempts - 1:
                await sleep(base_delay * (2 ** i))
    raise last
