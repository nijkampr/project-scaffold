import sqlite3
import unittest

from ledger_service.cold_writeoffs import book, statement, store


class ColdWriteoffs(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.holds = sqlite3.connect(":memory:")
        self.holds.execute("CREATE TABLE holds (number INTEGER PRIMARY KEY, order_no TEXT, state TEXT, day TEXT)")
        self.conn.execute("INSERT INTO goods VALUES ('TC1', 'assen', 800)")

    def tearDown(self):
        self.conn.close()
        self.holds.close()

    def held(self):
        self.holds.execute("INSERT INTO holds VALUES (1, 'TC1', 'held', '2026-01-20')")

    def test_a_hold_is_booked_once(self):
        self.held()
        book.run(self.conn, self.holds, "2026-01-21")
        book.run(self.conn, self.holds, "2026-01-22")
        self.assertEqual([r["cents"] for r in self.conn.execute("SELECT cents FROM entries")], [-800])

    def test_a_statement_per_shop(self):
        self.held()
        book.run(self.conn, self.holds, "2026-01-21")
        self.assertEqual(statement.close(self.conn, "2026-01-26"), ["WS-assen-20260119"])


if __name__ == "__main__":
    unittest.main()
