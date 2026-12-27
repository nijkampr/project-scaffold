import unittest

from checkout_api.gift_sales import sale, store


class GiftSalesTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)

    def sold(self, card="GC-000001", paid=2500):
        return sale.take(self.conn, {"card": card, "seller": "web", "buyer": "private", "face": 2500, "paid": paid,
                                     "at": "2026-01-12T10:00:00Z"})

    def test_a_sale_is_kept_with_what_was_paid(self):
        self.sold()
        row = self.conn.execute("SELECT * FROM sales").fetchone()
        self.assertEqual((row["face_cents"], row["paid_cents"], row["day"]), (2500, 2500, "2026-01-12"))

    def test_a_message_that_comes_twice(self):
        self.assertEqual([self.sold(), self.sold()], [True, False])
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM sales").fetchone()[0], 1)


if __name__ == "__main__":
    unittest.main()
