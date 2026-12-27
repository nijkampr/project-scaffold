import unittest

from ledger_service.gift_takings import run, store


class GiftTakingsTest(unittest.TestCase):
    def test_what_was_paid_per_day_and_seller(self):
        conn, sales = store.connect(":memory:"), store.connect(":memory:")
        self.addCleanup(conn.close)
        self.addCleanup(sales.close)
        sales.execute("CREATE TABLE sales (day TEXT, seller TEXT, paid_cents INTEGER)")
        sales.executemany("INSERT INTO sales VALUES (?, ?, ?)", [
            ("2026-01-15", "web", 2500), ("2026-01-15", "web", 0), ("2026-01-16", "web", 900)])
        self.assertEqual(run.run(conn, sales, "2026-01-16"), 1)
        self.assertEqual(conn.execute("SELECT cents FROM days").fetchone()[0], 2500)


if __name__ == "__main__":
    unittest.main()
