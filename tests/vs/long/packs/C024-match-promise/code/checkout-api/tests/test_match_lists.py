import unittest

from checkout_api.match_lists import store, take

LIST = {"list": 11, "rival": "dirkzwager", "day": "2026-01-20", "lines": [{"article": "GA-1", "pack": 500, "cents": 199}]}


class MatchLists(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.conn.execute("INSERT INTO articles VALUES ('GA-1', 'coffee', 500, 'g')")

    def rows(self):
        return [tuple(r) for r in self.conn.execute("SELECT list, rival, article, cents, off FROM offers")]

    def test_a_line_of_a_listed_rival(self):
        self.assertEqual(take.take(self.conn, LIST, ["dirkzwager"]), 1)
        self.assertEqual(self.rows(), [(11, "dirkzwager", "GA-1", 199, None)])

    def test_a_list_that_comes_twice(self):
        take.take(self.conn, LIST, ["dirkzwager"])
        self.assertEqual(take.take(self.conn, LIST, ["dirkzwager"]), 0)
        self.assertEqual(len(self.rows()), 1)

    def test_a_rival_who_is_not_listed(self):
        self.assertEqual(take.take(self.conn, LIST, ["veemarkt"]), 0)
        self.assertEqual(self.rows(), [])
