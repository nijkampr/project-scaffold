import sqlite3
import unittest

from ledger_service.shift_books import book, statement, store


class Books(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.pay = sqlite3.connect(":memory:")
        self.pay.row_factory = sqlite3.Row
        self.addCleanup(self.conn.close)
        self.addCleanup(self.pay.close)
        self.pay.execute("CREATE TABLE lines (id, driver, carrier, day, from_at, cents, made_on, corrects)")

    def line(self, ident, cents=9600, day="2026-01-20", corrects=None):
        self.pay.execute("INSERT INTO lines VALUES (?, 'DR-1', 'veldhof', ?, ?, ?, '2026-01-21', ?)",
                         (ident, day, day + "T07:00:00Z", cents, corrects))

    def booked(self):
        return [tuple(row) for row in self.conn.execute("SELECT kind, ref, cents FROM entries ORDER BY id")]

    def test_a_line_is_booked_once(self):
        self.line("PL-1")
        book.run(self.conn, self.pay, "2026-01-21")
        book.run(self.conn, self.pay, "2026-01-22")
        self.assertEqual(self.booked(), [("pay", "PL-1", 9600)])

    def test_a_correction(self):
        self.line("PL-1")
        self.line("PL-2", -100, corrects="PL-1")
        book.run(self.conn, self.pay, "2026-01-21")
        self.assertEqual(self.booked(), [("pay", "PL-1", 9600), ("correction", "PL-2", -100)])

    def test_the_statement_of_a_week(self):
        self.line("PL-1")
        book.run(self.conn, self.pay, "2026-01-21")
        self.assertEqual(statement.close(self.conn, "2026-01-26"), 1)
