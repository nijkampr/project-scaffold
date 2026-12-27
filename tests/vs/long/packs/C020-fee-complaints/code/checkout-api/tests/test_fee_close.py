import unittest

from checkout_api.fee_close import close, store

RATES = {"day": 495, "evening": 545, "hour": 795}


class FeeClose(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")

    def order(self, order_no, kind="day", goods=2000, day="2026-01-21", off=0, customer="KL1", cents=495):
        self.conn.execute("INSERT INTO orders (order_no, customer, kind, day, goods, off, placed_at) VALUES "
                          "(?, ?, ?, ?, ?, ?, '2026-01-19T10:00:00Z')", (order_no, customer, kind, day, goods, off))
        self.conn.execute("INSERT INTO quotes (order_no, goods, off, cents) VALUES (?, ?, ?, ?)", (order_no, goods, off, cents))

    def fees(self):
        return [tuple(r) for r in self.conn.execute("SELECT order_no, cents FROM fees ORDER BY order_no")]

    def test_the_orders_of_tomorrow_get_a_price_once(self):
        self.order("DF1")
        self.order("DF2", day="2026-01-25")
        close.run(self.conn, "2026-01-20", RATES)
        close.run(self.conn, "2026-01-20", RATES)
        self.assertEqual(self.fees(), [("DF1", 495)])

    def test_the_price_of_the_day_of_ordering(self):
        self.order("DF1", cents=470)
        close.run(self.conn, "2026-01-20", RATES)
        self.assertEqual(self.fees(), [("DF1", 470)])
