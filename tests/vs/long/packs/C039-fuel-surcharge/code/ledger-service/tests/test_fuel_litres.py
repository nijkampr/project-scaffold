import unittest

from ledger_service.fuel_litres import count, store


class Test(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)

    def test_a_van_has_one_total_a_month(self):
        self.conn.executemany("INSERT INTO fills VALUES (?, 'FV-101', ?, ?)", [("TP-1", "2026-01-20", 30000), ("TP-2", "2026-01-22", 20000)])
        count.count(self.conn, "2026-01-25")
        self.assertEqual(tuple(self.conn.execute("SELECT * FROM totals").fetchone()), ("FV-101", "2026-01", 50000))

if __name__ == "__main__":
    unittest.main()
