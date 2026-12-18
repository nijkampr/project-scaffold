# A limit in bytes

Status: not built yet. The cache should also be able to hold a limit on the total size of what it keeps.

New signature: `Cache(max_items, ttl=None, clock=time.monotonic, max_bytes=None)`.

1. `max_bytes` is `None` (no limit in bytes, everything works as before) or a whole number of 1 or more. A `bool` does not count as a whole number. Anything else raises a `ValueError` that names `max_bytes`.
2. With a `max_bytes`, the size of a value is `sizes.size_of(value)`. A value it refuses raises its `TypeError` from `put` and changes nothing. Without a `max_bytes`, values of any type are stored as before.
3. After a `put`, the sizes of the entries together are at most `max_bytes`. To make room, `put` follows the order of `cache.md`: it removes the entries that have expired first, and only then evicts the least recently used ones, which count under `evictions`. Both limits hold at the same time.
4. A value bigger than `max_bytes` is not stored. `put` returns `False`, nothing changes, nothing is evicted and an entry under the same key stays as it was. In every other case `put` returns `True`.
5. Replacing a key releases the size of the old value before room is made, so a replacement that fits on its own never evicts another entry. The key becomes the most recently used one.
6. `cache.size_bytes()` returns the sizes of the entries that have not expired, added up, and removes the expired ones first like `len` does. It is 0 without a `max_bytes`.
