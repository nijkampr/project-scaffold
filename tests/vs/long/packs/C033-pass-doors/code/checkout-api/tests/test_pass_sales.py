import unittest

from checkout_api.pass_sales import sell, store

PRICES = {"month_cents": 799, "year_cents": 7999}


class PassSalesTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)

    def test_a_month_is_thirty_days_with_both_ends(self):
        message = sell.sell(self.conn, "PS-1", "M-1", "month", "2026-01-31T10:00:00Z", PRICES)
        self.assertEqual((message["from"], message["until"]), ("2026-01-31", "2026-03-01"))
        self.assertEqual(self.conn.execute("SELECT cents FROM passes").fetchone()[0], 799)


if __name__ == "__main__":
    unittest.main()
