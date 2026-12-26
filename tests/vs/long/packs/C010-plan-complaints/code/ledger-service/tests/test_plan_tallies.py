import unittest

from ledger_service.plan_tallies import store, tally


class Tallies(unittest.TestCase):
    def test_a_day_is_tallied_once(self):
        conn = store.connect(":memory:")
        self.addCleanup(conn.close)
        conn.execute("INSERT INTO drops VALUES ('DL-1', 'TP1', 'veldhof', '2026-01-05')")
        conn.execute("INSERT INTO drops VALUES ('DL-2', 'TP2', 'veldhof', '2026-01-05')")
        self.assertEqual(tally.run(conn, "2026-01-06", 180), 1)
        self.assertEqual(tally.run(conn, "2026-01-07", 180), 0)
        self.assertEqual(conn.execute("SELECT cents FROM tallies").fetchone()[0], 360)
