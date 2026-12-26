import unittest

from settlement_worker.plan_gifts import run, store


class Gifts(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)

    def test_the_days_that_are_left(self):
        self.conn.execute("INSERT INTO gifts VALUES ('GF-1', 'MB-9', 600, '2026-01-01', 30, '2026-01-16')")
        self.assertEqual(run.run(self.conn, "2026-01-17", 30), [("GF-1", 300)])
        self.assertEqual(run.run(self.conn, "2026-01-18", 30), [])
