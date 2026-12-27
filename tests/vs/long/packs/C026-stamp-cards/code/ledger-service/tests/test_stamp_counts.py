import unittest

from ledger_service.stamp_counts import count, store


class StampCountsTest(unittest.TestCase):
    def test_a_day_is_counted_once(self):
        conn = store.connect(":memory:")
        self.addCleanup(conn.close)
        conn.execute("INSERT INTO movements VALUES (1, 'SB-1', 5, '2026-01-20', '2026-01-20T10:00:00Z')")
        self.assertEqual(count.run(conn, "2026-01-20"), 5)
        conn.execute("INSERT INTO movements VALUES (2, 'SB-2', 7, '2026-01-20', '2026-01-21T10:00:00Z')")
        self.assertEqual(count.run(conn, "2026-01-21"), 7)


if __name__ == "__main__":
    unittest.main()
