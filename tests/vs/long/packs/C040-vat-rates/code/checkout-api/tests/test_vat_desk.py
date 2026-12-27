import unittest

from checkout_api.vat_desk import receipt, store
from checkout_api.vat_rates import store as rates_store, take


class DeskTest(unittest.TestCase):
    def setUp(self):
        self.conn, self.rates = store.connect(":memory:"), rates_store.connect(":memory:")
        self.addCleanup(self.conn.close)
        self.addCleanup(self.rates.close)
        take.take(self.rates, {"sku": "P-2", "name": "wine", "percent": 21, "day": "2026-01-05"})

    def test_a_phone_order(self):
        message = {"order": "PH1", "day": "2026-01-20", "lines": [{"sku": "P-2", "qty": 1, "cents": 605}]}
        self.assertEqual(receipt.make(self.conn, self.rates, message), "VD-1")
        self.assertEqual(tuple(self.conn.execute("SELECT shop, percent, vat FROM lines").fetchone()), ("phone", 21, 105))
        self.assertIsNone(receipt.make(self.conn, self.rates, message))

if __name__ == "__main__":
    unittest.main()
