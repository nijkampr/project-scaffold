import sqlite3
import unittest

from settlement_worker.shift_slips import store, write


class Slips(unittest.TestCase):
    def test_a_slip_a_driver(self):
        conn, pay = store.connect(":memory:"), sqlite3.connect(":memory:")
        pay.row_factory = sqlite3.Row
        self.addCleanup(conn.close)
        self.addCleanup(pay.close)
        pay.execute("CREATE TABLE lines (driver, day, minutes, cents)")
        pay.execute("INSERT INTO lines VALUES ('DR-1', '2026-01-20', 240, 9600)")
        self.assertEqual(write.write(conn, pay, "2026-01-26"), 1)
        self.assertEqual(write.write(conn, pay, "2026-02-02"), 0)
