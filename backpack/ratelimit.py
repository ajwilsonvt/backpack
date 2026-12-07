"""Limits repeated attempts. The app depends on the interface, so a shared
store can replace the in-process one when there is more than one server."""
import abc
import threading
import time
from collections import deque
from collections.abc import Callable


class RateLimiter(abc.ABC):

    @abc.abstractmethod
    def attempt(self, key: str) -> int:
        """Records an attempt. Returns 0 if allowed, else seconds to wait."""

    @abc.abstractmethod
    def reset(self, key: str) -> None:
        """Forgets a key, after it proves itself."""


class MemoryRateLimiter(RateLimiter):
    """A sliding window per key."""

    def __init__(self, limit: int, window_seconds: float, clock: Callable[[], float] = time.monotonic,
                 max_keys: int = 10000) -> None:
        self._limit = limit
        self._window = window_seconds
        self._clock = clock
        self._max_keys = max_keys
        self._attempts: dict[str, deque[float]] = {}
        self._lock = threading.Lock()

    def attempt(self, key: str) -> int:
        with self._lock:
            now = self._clock()
            if len(self._attempts) >= self._max_keys:
                self._attempts = {k: v for k, v in self._attempts.items() if v[-1] > now - self._window}
            recent = self._attempts.setdefault(key, deque())
            while recent and recent[0] <= now - self._window:
                recent.popleft()
            if len(recent) >= self._limit:
                return int(recent[0] + self._window - now) + 1
            recent.append(now)
            return 0

    def reset(self, key: str) -> None:
        with self._lock:
            self._attempts.pop(key, None)
