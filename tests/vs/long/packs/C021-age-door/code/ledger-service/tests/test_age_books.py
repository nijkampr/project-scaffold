import os
import sqlite3
import tempfile
import unittest

from ledger_service.age_books import book, statement, store


class Books(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.conn = store.connect(os.path.join(folder.name, "a.db"))
        self.addCleanup(self.conn.close)
        self.refunds = sqlite3.connect(":memory:")
        self.addCleanup(self.refunds.close)
        self.refunds.row_factory = sqlite3.Row
        self.refunds.execute("CREATE TABLE refunds (id TEXT, order_no TEXT, cents INTEGER, state TEXT, made_on TEXT)")
        self.conn.execute("INSERT INTO orders VALUES ('TA1', 'delft')")

    def refund(self, ident, cents, made_on="2026-01-20"):
        self.refunds.execute("INSERT INTO refunds VALUES (?, 'TA1', ?, 'open', ?)", (ident, cents, made_on))

    def booked(self):
        return [tuple(row) for row in self.conn.execute("SELECT shop, ref, cents FROM entries ORDER BY id")]

    def test_a_refund_is_booked_to_the_shop_of_the_order(self):
        self.refund("AR-1", 500)
        book.run(self.conn, self.refunds, "2026-01-21")
        self.assertEqual(self.booked(), [("delft", "AR-1", -500)])

    def test_a_statement_per_shop(self):
        self.refund("AR-1", 500)
        book.run(self.conn, self.refunds, "2026-01-21")
        self.assertEqual(statement.run(self.conn, "2026-01-26"), ["AS-delft-20260119"])
