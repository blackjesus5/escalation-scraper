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
