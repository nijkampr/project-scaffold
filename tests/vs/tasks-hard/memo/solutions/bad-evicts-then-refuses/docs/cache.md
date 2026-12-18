# The cache

`Cache(max_items, ttl=None, clock=time.monotonic, max_bytes=None)` keeps at most `max_items` entries, and with `max_bytes` also at most that many bytes, see `max-bytes.md`. `max_items` is a whole number of 1 or more and `ttl` is `None` or a number of seconds above 0, otherwise a `ValueError` names the argument.

**Reading.** `get(key, default=None)` returns the value, or `default` for a key that is not there or has expired. A hit makes the key the most recently used one. `len(cache)` counts the entries that have not expired.

**Time to live.** An entry expires `ttl` seconds after it was put. A `get` does not extend that. An expired entry is removed when it is next met (by `get`, `put`, `len` or `stats`) and counts once under `expired`.

**Writing.** `put(key, value)` first removes every entry that has expired. If the cache is still over `max_items`, it evicts the least recently used entries until it fits, and each of those counts under `evictions`. Putting a key that exists replaces its value and makes it the most recently used.

**Counters.** `stats()` returns `{"hits", "misses", "evictions", "expired"}`. `get` counts a hit or a miss. An entry that left because it expired is never counted as an eviction.

`sizes.size_of(value)` is the size of a value in bytes: `bytes` count their length and text counts the length of its UTF-8 encoding (`"é"` is 2). Any other type raises a `TypeError`.
