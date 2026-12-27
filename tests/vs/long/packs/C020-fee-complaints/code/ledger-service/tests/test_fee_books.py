import unittest

from ledger_service.fee_books import book, store


class FeeBooks(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")

    def message(self, msg, source, order_no, kind="charge", cents=495):
        self.conn.execute("INSERT INTO messages VALUES (?, ?, ?, ?, ?, '2026-01-20')", (msg, source, order_no, kind, cents))

    def booked(self):
        return [tuple(r) for r in self.conn.execute("SELECT source, cents FROM entries ORDER BY id")]

    def test_a_charge_is_income(self):
        self.message("M-1", "CF-1", "DF1")
        book.run(self.conn, "2026-01-21")
        book.run(self.conn, "2026-01-22")
        self.assertEqual(self.booked(), [("CF-1", 495)])
