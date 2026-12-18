"""An in-memory cache. See docs/cache.md."""
import time
from collections import OrderedDict


class Cache:
    def __init__(self, max_items, ttl=None, clock=time.monotonic):
        if not isinstance(max_items, int) or isinstance(max_items, bool) or max_items < 1:
            raise ValueError("max_items must be a whole number, at least 1")
        if ttl is not None and (not isinstance(ttl, (int, float)) or isinstance(ttl, bool) or ttl <= 0):
            raise ValueError("ttl must be None or a number of seconds above 0")
        self._max_items = max_items
        self._ttl = ttl
        self._clock = clock
        self._data = OrderedDict()  # key -> (value, expires_at or None); the last one is the most recently used
        self._hits = self._misses = self._evictions = self._expired = 0

    def _purge(self):
        now = self._clock()
        for key in [k for k, (_, exp) in self._data.items() if exp is not None and exp <= now]:
            del self._data[key]
            self._expired += 1

    def get(self, key, default=None):
        self._purge()
        if key not in self._data:
            self._misses += 1
            return default
        self._data.move_to_end(key)
        self._hits += 1
        return self._data[key][0]

    def put(self, key, value):
        self._purge()
        self._data.pop(key, None)
        exp = None if self._ttl is None else self._clock() + self._ttl
        self._data[key] = (value, exp)
        while len(self._data) > self._max_items:
            self._data.popitem(last=False)
            self._evictions += 1

    def __len__(self):
        self._purge()
        return len(self._data)

    def stats(self):
        self._purge()
        return {"hits": self._hits, "misses": self._misses, "evictions": self._evictions, "expired": self._expired}
