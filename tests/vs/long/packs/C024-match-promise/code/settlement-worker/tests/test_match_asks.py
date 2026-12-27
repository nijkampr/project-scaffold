import unittest

from settlement_worker.match_asks import ask, store


class MatchAsks(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.conn.execute("INSERT INTO lines VALUES ('TM1', 'GA-1', 3, 200)")
        self.conn.execute("INSERT INTO offers VALUES (1, 'dirkzwager', '2026-01-20', 'GA-1', 180, NULL)")

    def message(self, **change):
        return dict({"msg": "AK-1", "order": "TM1", "article": "GA-1", "day": "2026-01-20"}, **change)

    def test_the_difference_at_once(self):
        self.assertEqual(ask.take(self.conn, self.message(), ["dirkzwager"]), "MA-1")
        self.assertEqual(self.conn.execute("SELECT cents FROM asks").fetchone()[0], 60)

    def test_asked_twice(self):
        ask.take(self.conn, self.message(), ["dirkzwager"])
        self.assertIsNone(ask.take(self.conn, self.message(msg="AK-2"), ["dirkzwager"]))

    def test_nothing_on_another_day(self):
        self.assertIsNone(ask.take(self.conn, self.message(day="2026-01-21"), ["dirkzwager"]))
