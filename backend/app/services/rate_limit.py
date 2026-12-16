"""Sliding-window rate limiter: at most `limit` posts in any `window` seconds."""
import math
import threading
import time
from collections import defaultdict, deque


class SlidingWindowLimiter:
    def __init__(self, limit: int = 5, window: float = 60.0, clock=time.monotonic):
        self.limit = limit
        self.window = window
        self._clock = clock
        self._hits: dict[str, deque] = defaultdict(deque)
        self._lock = threading.Lock()  # requests run in several threads

    def try_acquire(self, key: str) -> int:
        """Returns 0 and records the post if allowed, else seconds to wait."""
        with self._lock:
            now = self._clock()
            hits = self._hits[key]
            while hits and hits[0] <= now - self.window:   # forget old posts
                hits.popleft()
            if len(hits) >= self.limit:
                return max(1, math.ceil(hits[0] + self.window - now))
            hits.append(now)
            return 0

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()


# One shared instance. State is in memory, so it works for ONE server process.
comment_limiter = SlidingWindowLimiter(limit=5, window=60.0)
