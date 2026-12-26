import unittest

from ledger_service.deal_tallies import count, store


class DealTalliesTest(unittest.TestCase):
    def test_each_move_counts_once(self):
        conn = store.connect(":memory:")
        self.addCleanup(conn.close)
        conn.execute("INSERT INTO moves VALUES (1, 'DL-1', 'NW1', 3, '2026-01-20T10:00:00Z')")
        conn.execute("INSERT INTO moves VALUES (2, 'DL-1', 'NW1', 1, '2026-01-20T11:00:00Z')")
        self.assertEqual((count.run(conn, "2026-01-21"), count.run(conn, "2026-01-22")), (2, 0))
        self.assertEqual(conn.execute("SELECT units FROM tallies").fetchone()[0], 4)
