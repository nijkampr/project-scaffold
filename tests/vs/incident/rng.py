"""A seeded random stream that gives the same numbers on every Python 3 and every host.

Only Random.random() is used: the methods built on it (randrange, shuffle) changed between versions.
"""
import random


class Stream:
    def __init__(self, *name):
        self._r = random.Random(":".join(str(part) for part in name))

    def chance(self, p):
        return self._r.random() < p

    def between(self, low, high):
        """An integer from low to high, both included."""
        return low + int(self._r.random() * (high - low + 1))

    def pick(self, items):
        return items[int(self._r.random() * len(items))]

    def sample(self, items, count):
        """count items, in their order in the list."""
        left = list(range(len(items)))
        taken = [left.pop(int(self._r.random() * len(left))) for _ in range(min(count, len(left)))]
        return [items[i] for i in sorted(taken)]

    def hex(self, digits):
        return "".join("0123456789abcdef"[int(self._r.random() * 16)] for _ in range(digits))
