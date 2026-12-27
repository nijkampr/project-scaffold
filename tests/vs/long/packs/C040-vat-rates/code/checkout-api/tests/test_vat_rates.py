import unittest

from checkout_api.vat_rates import store, take


class RatesTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)

    def test_a_rate_is_kept(self):
        take.take(self.conn, {"sku": "P-1", "name": "bread", "percent": 9, "day": "2026-01-05"})
        self.assertEqual(self.conn.execute("SELECT percent FROM products").fetchone()[0], 9)
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM changes").fetchone()[0], 1)

if __name__ == "__main__":
    unittest.main()
