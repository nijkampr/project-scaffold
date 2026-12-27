import unittest

from ledger_service.refer_totals import count, store


class ReferTotalsTest(unittest.TestCase):
    def setUp(self):
        self.conn, self.orders = store.connect(":memory:"), store.sqlite3.connect(":memory:")
        self.orders.row_factory = store.sqlite3.Row
        self.addCleanup(self.conn.close)
        self.addCleanup(self.orders.close)
        self.orders.execute("CREATE TABLE orders (depot TEXT, seq INTEGER)")

    def test_once(self):
        self.orders.execute("INSERT INTO orders VALUES ('north', 1)")
        self.assertEqual(count.run(self.conn, self.orders, "2026-01-21"), {"north": 1})
        self.assertEqual(count.run(self.conn, self.orders, "2026-01-22"), {})
