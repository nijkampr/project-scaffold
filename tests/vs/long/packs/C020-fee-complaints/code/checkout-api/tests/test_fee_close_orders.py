import unittest

from checkout_api.fee_close import orders, store


class FeeOrders(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")

    def place(self, order_no="DF1", kind="day", off=0):
        orders.place(self.conn, order_no, "KL1", kind, "2026-01-21", 2000, off, 495, 0, "2026-01-19T10:00:00Z")

    def test_an_order_keeps_what_was_shown(self):
        self.place()
        self.assertEqual(self.conn.execute("SELECT cents FROM quotes").fetchone()[0], 495)

    def test_a_window_nobody_has_is_refused(self):
        with self.assertRaises(orders.Refused):
            self.place(kind="night")

    def test_more_off_than_the_basket_holds_is_refused(self):
        with self.assertRaises(orders.Refused):
            self.place(off=2500)

    def test_an_order_is_called_off_once(self):
        self.place()
        orders.cancel(self.conn, "DF1")
        with self.assertRaises(orders.Refused):
            orders.cancel(self.conn, "DF1")

    def test_a_closed_order_stays(self):
        self.place()
        self.conn.execute("INSERT INTO fees VALUES ('DF1', 495, NULL, '2026-01-20')")
        with self.assertRaises(orders.Refused):
            orders.cancel(self.conn, "DF1")


if __name__ == "__main__":
    unittest.main()
