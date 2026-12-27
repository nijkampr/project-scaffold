import unittest

from checkout_api.vat_receipts import receipt, store
from checkout_api.vat_rates import store as rates_store, take


class ReceiptTest(unittest.TestCase):
    def setUp(self):
        self.conn, self.rates = store.connect(":memory:"), rates_store.connect(":memory:")
        self.addCleanup(self.conn.close)
        self.addCleanup(self.rates.close)
        for sku, percent in (("P-1", 9), ("P-2", 21)):
            take.take(self.rates, {"sku": sku, "name": sku, "percent": percent, "day": "2026-01-05"})

    def order(self, day="2026-01-20"):
        return receipt.make(self.conn, self.rates, {"order": "TV1", "shop": "delft", "day": day, "lines": [
            {"sku": "P-1", "qty": 1, "cents": 218}, {"sku": "P-2", "qty": 2, "cents": 1210}]})

    def test_the_tax_of_each_line(self):
        self.order()
        self.assertEqual([tuple(r) for r in self.conn.execute("SELECT percent, vat FROM lines ORDER BY id")],
                         [(9, 18), (21, 210)])

    def test_a_receipt_is_made_once(self):
        self.assertEqual(self.order(), "VR-1")
        self.assertIsNone(self.order())

    def test_the_tax_is_rounded_half_up(self):
        self.assertEqual([receipt.vat_of(100, 9), receipt.vat_of(121, 21), receipt.vat_of(0, 21)], [8, 21, 0])

if __name__ == "__main__":
    unittest.main()
