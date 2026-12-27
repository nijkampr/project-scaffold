import unittest

from ledger_service.locker_books import book, statement, store


class BooksTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)

    def came(self, msg, shop="hoorn"):
        self.conn.execute("INSERT INTO incoming VALUES (?, 'return', ?, 'TL1', ?, '2026-01-20')", (msg, "RT-" + msg, shop))

    def test_a_return_is_booked_once(self):
        self.came("m-1")
        book.run(self.conn, "2026-01-21", 125)
        self.assertEqual(book.run(self.conn, "2026-01-22", 125), [])
        self.assertEqual(self.conn.execute("SELECT SUM(cents) FROM entries").fetchone()[0], -125)

    def test_a_statement(self):
        self.came("m-1")
        book.run(self.conn, "2026-01-21", 125)
        self.assertEqual(statement.close(self.conn, "2026-01-26"), ["SB-hoorn-20260119"])
