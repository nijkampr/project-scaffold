import unittest

from checkout_api.vat_counter import store, till
from checkout_api.vat_rates import store as rates_store, take


class CounterTest(unittest.TestCase):
    def setUp(self):
        self.conn, self.rates = store.connect(":memory:"), rates_store.connect(":memory:")
        self.addCleanup(self.conn.close)
        self.addCleanup(self.rates.close)
        for sku, percent in (("P-1", 9), ("P-2", 21)):
            take.take(self.rates, {"sku": sku, "name": sku, "percent": percent, "day": "2026-01-05"})

    def test_the_tax_per_rate(self):
        till.sell(self.conn, self.rates, {"point": "P-01", "shop": "delft", "day": "2026-01-20", "lines": [
            {"sku": "P-1", "qty": 1, "cents": 218}, {"sku": "P-2", "qty": 1, "cents": 605}]})
        self.assertEqual([tuple(r) for r in self.conn.execute("SELECT percent, cents, vat FROM taxes ORDER BY percent")],
                         [(9, 218, 18), (21, 605, 105)])
        self.assertEqual(tuple(self.conn.execute("SELECT cents, vat FROM receipts").fetchone()), (823, 123))

if __name__ == "__main__":
    unittest.main()
