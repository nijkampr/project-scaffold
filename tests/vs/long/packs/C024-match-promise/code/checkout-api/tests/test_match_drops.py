import unittest

from checkout_api.match_drops import store, take

MESSAGE = {"msg": "HM-1", "order": "TM1", "round": "R-20260120-A", "at": "2026-01-20T08:12:00Z",
           "articles": [{"article": "GA-1", "units": 2}, {"article": "GA-2", "units": 1}]}


class MatchDrops(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")

    def test_a_row_for_each_article(self):
        self.assertEqual(take.take(self.conn, MESSAGE), 2)
        self.assertEqual([tuple(r) for r in self.conn.execute("SELECT article, units, day FROM handovers ORDER BY article")],
                         [("GA-1", 2, "2026-01-20"), ("GA-2", 1, "2026-01-20")])
