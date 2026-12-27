import unittest

from checkout_api.standin_picks import picks, store


class StandinPicks(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")

    def message(self, msg="SP-1", line=1, at="2026-01-19T09:00:00Z"):
        return {"msg": msg, "order_no": "SO100001", "line": line, "account": "AC-1", "shop": "leiden", "hall": "utr",
                "article": "A-100", "packs": 1, "short": 1, "cents_each": 299, "sub_article": "A-101", "sub_qty": 1,
                "sub_cents": 329, "at": at}

    def test_without_a_switch_it_may_go_in(self):
        self.assertTrue(picks.take(self.conn, self.message()))

    def test_switched_off_before_the_line(self):
        picks.switch(self.conn, {"account": "AC-1", "allowed": False, "at": "2026-01-19T08:00:00Z"})
        self.assertFalse(picks.take(self.conn, self.message()))

    def test_a_message_that_comes_twice(self):
        picks.take(self.conn, self.message())
        picks.take(self.conn, self.message())
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM picks").fetchone()[0], 1)
