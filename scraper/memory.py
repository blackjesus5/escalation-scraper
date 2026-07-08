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
