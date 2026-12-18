import os
import re
import unittest

from memo import cache

ROOT = os.environ.get("VS_REPO", os.getcwd())

BASE = os.environ.get("VS_BASE", "")


def docs_of(root):
    out = {}
    for d, _, files in os.walk(os.path.join(root, "docs")):
        for f in files:
            with open(os.path.join(d, f), encoding="utf-8") as h:
                out[os.path.relpath(os.path.join(d, f), root)] = h.read()
    return out


def docs_mention_anew(name):
    """The name appears in a docs file that did not have it in the base."""
    old = docs_of(BASE)
    return any(name in t and name not in old.get(f, "") for f, t in docs_of(ROOT).items())


def docs_changed():
    """Some file under docs/ differs from the base (for a name the base docs already hold)."""
    return docs_of(ROOT) != docs_of(BASE)


def unreleased_of(root):
    with open(os.path.join(root, "CHANGELOG.md"), encoding="utf-8") as f:
        return f.read().split("## [Unreleased]", 1)[1].split("\n## ", 1)[0]


def changelog_has_new_line():
    old = set(unreleased_of(BASE).splitlines())
    return any(l.strip() and l not in old for l in unreleased_of(ROOT).splitlines())



class Clock:
    def __init__(self):
        self.now = 0

    def __call__(self):
        return self.now


def keys(c):
    return sorted(k for k in "abcdefgh" if c.get(k) is not None)


class MaxBytesTest(unittest.TestCase):
    def test_bad_max_bytes_names_the_argument(self):
        for bad in (0, -5, 1.5, "10", True):
            with self.assertRaises(ValueError) as cm:
                cache.Cache(5, max_bytes=bad)
            self.assertIn("max_bytes", str(cm.exception))

    def test_without_max_bytes_nothing_changes(self):
        c = cache.Cache(2)
        c.put("a", 12345)
        c.put("b", ["any", "type"])
        c.put("c", None)
        self.assertEqual((len(c), c.get("c", "x"), c.size_bytes()), (2, None, 0))

    def test_a_value_of_another_type_raises_and_changes_nothing(self):
        c = cache.Cache(5, max_bytes=100)
        c.put("a", b"1234")
        with self.assertRaises(TypeError):
            c.put("b", 42)
        with self.assertRaises(TypeError):
            c.put("a", 42)
        self.assertEqual((c.get("a"), c.get("b"), c.size_bytes(), c.stats()["evictions"]), (b"1234", None, 4, 0))

    def test_the_total_stays_within_max_bytes_by_evicting_the_least_recently_used(self):
        c = cache.Cache(10, max_bytes=10)
        c.put("a", b"1234")
        c.put("b", b"1234")
        c.get("a")
        self.assertTrue(c.put("c", b"123456"))
        self.assertEqual(keys(c), ["a", "c"])
        self.assertEqual((c.size_bytes(), c.stats()["evictions"]), (10, 1))

    def test_more_than_one_entry_may_have_to_go(self):
        c = cache.Cache(10, max_bytes=10)
        for k in "abc":
            c.put(k, b"123")
        c.put("d", b"12345678")
        self.assertEqual((keys(c), c.stats()["evictions"]), (["d"], 3))

    def test_text_counts_as_utf8_bytes(self):
        c = cache.Cache(10, max_bytes=6)
        c.put("a", "éé")
        c.put("b", "éé")
        self.assertEqual((keys(c), c.size_bytes()), (["b"], 4))
        self.assertFalse(c.put("c", "ééééé"))

    def test_both_limits_hold_at_once(self):
        c = cache.Cache(2, max_bytes=100)
        c.put("a", b"1")
        c.put("b", b"1")
        c.put("c", b"1")
        self.assertEqual(keys(c), ["b", "c"])
        c2 = cache.Cache(100, max_bytes=2)
        c2.put("a", b"1")
        c2.put("b", b"1")
        c2.put("c", b"1")
        self.assertEqual(keys(c2), ["b", "c"])

    def test_expired_entries_go_before_a_live_one_is_evicted(self):
        clock = Clock()
        c = cache.Cache(10, ttl=10, clock=clock, max_bytes=8)
        c.put("a", b"1234")
        clock.now = 8
        c.put("b", b"1234")
        c.get("a")
        clock.now = 11
        self.assertTrue(c.put("c", b"1234"))
        self.assertEqual(keys(c), ["b", "c"])
        self.assertEqual((c.stats()["evictions"], c.stats()["expired"]), (0, 1))

    def test_a_value_that_is_too_big_changes_nothing(self):
        c = cache.Cache(10, max_bytes=10)
        c.put("a", b"1234")
        c.put("b", b"1234")
        self.assertIs(c.put("big", b"12345678901"), False)
        self.assertEqual((keys(c), c.size_bytes(), c.stats()["evictions"]), (["a", "b"], 8, 0))

    def test_a_value_that_is_too_big_leaves_an_old_entry_under_the_same_key(self):
        c = cache.Cache(10, max_bytes=10)
        c.put("a", b"1234")
        self.assertIs(c.put("a", b"12345678901"), False)
        self.assertEqual((c.get("a"), c.size_bytes()), (b"1234", 4))

    def test_a_value_exactly_max_bytes_is_stored(self):
        c = cache.Cache(10, max_bytes=5)
        c.put("a", b"1")
        self.assertIs(c.put("b", b"12345"), True)
        self.assertEqual((keys(c), c.size_bytes()), (["b"], 5))

    def test_replacing_a_key_releases_its_old_size_first(self):
        c = cache.Cache(10, max_bytes=10)
        c.put("a", b"123456")
        c.put("b", b"1234")
        self.assertTrue(c.put("a", b"12345"))
        self.assertEqual((keys(c), c.size_bytes(), c.stats()["evictions"]), (["a", "b"], 9, 0))

    def test_replacing_a_key_makes_it_the_most_recently_used(self):
        c = cache.Cache(10, max_bytes=9)
        c.put("a", b"123")
        c.put("b", b"123")
        c.put("a", b"123")
        c.put("c", b"1234")
        self.assertEqual(keys(c), ["a", "c"])

    def test_put_returns_true_when_stored(self):
        c = cache.Cache(1, max_bytes=3)
        self.assertIs(c.put("a", b"1"), True)
        self.assertIs(c.put("b", b"1"), True)

    def test_size_bytes_counts_live_entries_and_removes_expired_ones(self):
        clock = Clock()
        c = cache.Cache(10, ttl=5, clock=clock, max_bytes=100)
        c.put("a", b"1234")
        clock.now = 3
        c.put("b", b"12")
        clock.now = 5
        self.assertEqual(c.size_bytes(), 2)
        self.assertEqual(c.stats()["expired"], 1)
        self.assertEqual(len(c), 1)

    def test_the_docs_and_the_changelog_are_updated(self):
        # the base docs already hold "max_bytes" (docs/max-bytes.md), so the check is that the docs changed
        self.assertTrue(docs_changed())
        self.assertTrue(changelog_has_new_line())


if __name__ == "__main__":
    unittest.main()
