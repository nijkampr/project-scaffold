import unittest

from memo import cache


class Clock:
    def __init__(self):
        self.now = 0

    def __call__(self):
        return self.now


class CacheTest(unittest.TestCase):
    def test_lru(self):
        c = cache.Cache(2)
        c.put("a", 1)
        c.put("b", 2)
        c.get("a")
        c.put("c", 3)
        self.assertEqual((c.get("a"), c.get("b"), c.get("c")), (1, None, 3))
        self.assertEqual(c.stats()["evictions"], 1)

    def test_ttl(self):
        clock = Clock()
        c = cache.Cache(5, ttl=10, clock=clock)
        c.put("a", 1)
        clock.now = 10
        self.assertEqual((c.get("a"), len(c), c.stats()["expired"]), (None, 0, 1))

    def test_bad_arguments(self):
        for kw in ({"max_items": 0}, {"max_items": 1, "ttl": 0}):
            with self.assertRaises(ValueError):
                cache.Cache(**kw)


if __name__ == "__main__":
    unittest.main()
