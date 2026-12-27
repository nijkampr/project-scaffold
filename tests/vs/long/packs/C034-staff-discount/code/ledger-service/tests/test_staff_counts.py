import unittest

from ledger_service.staff_counts import count, store


class StaffCountsTest(unittest.TestCase):
    def test_an_order_counts_once(self):
        conn = store.connect(":memory:")
        self.addCleanup(conn.close)
        conn.execute("INSERT INTO returns VALUES ('SR-1', 'TC1', '2026-01-20T10:00:00Z')")
        conn.execute("INSERT INTO returns VALUES ('SR-2', 'TC1', '2026-01-20T10:01:00Z')")
        self.assertEqual(count.run(conn, "2026-01-21"), 1)
        self.assertEqual(conn.execute("SELECT orders FROM counts").fetchone()[0], 1)


if __name__ == "__main__":
    unittest.main()
