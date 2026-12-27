import unittest

from settlement_worker.fee_debits import charge, collect, store


class FeeDebits(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")

    def delivery(self, order_no, cents=495, ident="DL-1", day="2026-01-20"):
        self.conn.execute("INSERT OR IGNORE INTO closed VALUES (?, 'KL1', ?, ?)", (order_no, cents, day))
        self.conn.execute("INSERT INTO deliveries VALUES (?, ?, 1, 'utrecht', ?, ?)", (ident, order_no, day, day + "T10:00:00Z"))

    def test_a_delivery_is_charged_once(self):
        self.delivery("DF1")
        self.assertEqual(charge.run(self.conn, "2026-01-21"), ["CF-1"])
        self.assertEqual(charge.run(self.conn, "2026-01-22"), [])

    def test_a_free_delivery_is_not_charged(self):
        self.delivery("DF1", cents=0)
        self.assertEqual(charge.run(self.conn, "2026-01-21"), [])

    def test_the_debit_takes_what_is_open(self):
        self.delivery("DF1")
        charge.run(self.conn, "2026-01-21")
        self.assertEqual(collect.run(self.conn, "2026-01-22"), 1)
        self.assertEqual(collect.run(self.conn, "2026-01-23"), 0)
