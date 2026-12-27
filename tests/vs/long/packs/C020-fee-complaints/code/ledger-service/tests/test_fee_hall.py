import unittest

from ledger_service.fee_hall import count, store


class FeeHall(unittest.TestCase):
    def test_a_message_that_comes_twice_counts_once(self):
        conn = store.connect(":memory:")
        for msg in ("M-1", "M-2"):
            conn.execute("INSERT INTO messages VALUES (?, 'DF1', 'DF1', 'utrecht', 'charge', 495, '2026-01-20')", (msg,))
        self.assertEqual(count.run(conn, "2026-01-21"), 1)
        self.assertEqual(count.run(conn, "2026-01-22"), 0)
