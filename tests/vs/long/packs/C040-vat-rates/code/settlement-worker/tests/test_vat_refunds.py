import unittest

from settlement_worker.vat_refunds import refund, store
from checkout_api.vat_receipts import store as receipt_store


class RefundTest(unittest.TestCase):
    def setUp(self):
        self.conn, self.receipts = store.connect(":memory:"), receipt_store.connect(":memory:")
        self.addCleanup(self.conn.close)
        self.addCleanup(self.receipts.close)
        self.receipts.execute("INSERT INTO lines VALUES ('VL-1', 'VR-1', 'TV1', 'delft', 'P-2', 1, 605, 21, 105, "
                              "'2026-01-19')")

    def press(self, cents):
        return refund.make(self.conn, self.receipts, {"line": "VL-1", "cents": cents, "day": "2026-01-20"})

    def rows(self):
        return [tuple(r) for r in self.conn.execute("SELECT kind, cents, vat FROM refunds ORDER BY id")]

    def test_the_tax_goes_back_with_the_money(self):
        self.press(121)
        self.assertEqual(self.rows(), [("refund", 121, 21)])

    def test_a_refund_that_is_taken_back(self):
        first = self.press(121)
        self.assertEqual(refund.take_back(self.conn, {"refund": first, "day": "2026-01-21"}), "VF-2")
        self.assertIsNone(refund.take_back(self.conn, {"refund": first, "day": "2026-01-21"}))
        self.assertEqual(self.rows()[1], ("reversal", 121, 21))

if __name__ == "__main__":
    unittest.main()
