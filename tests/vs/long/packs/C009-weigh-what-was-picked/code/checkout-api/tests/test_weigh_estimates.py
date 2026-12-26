import unittest

from checkout_api.weigh_estimates import order, store


class Estimates(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")

    def test_a_line_is_charged_at_its_price(self):
        line = order.place(self.conn, "TW1", "delft", "gouda", 1400, 500, "2026-01-19T10:00:00Z")
        self.assertEqual(self.conn.execute("SELECT cents FROM estimates WHERE line = ?", (line,)).fetchone()[0], 700)

    def test_half_a_cent_goes_up(self):
        self.assertEqual(order.cents_for(199, 500), 100)

    def test_a_line_without_weight_is_refused(self):
        with self.assertRaises(ValueError):
            order.place(self.conn, "TW1", "delft", "gouda", 1400, 0, "2026-01-19T10:00:00Z")


if __name__ == "__main__":
    unittest.main()
