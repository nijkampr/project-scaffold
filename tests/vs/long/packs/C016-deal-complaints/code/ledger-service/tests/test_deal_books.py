import unittest

from ledger_service.deal_books import book, statement, store


class DealBooksTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)

    def message(self, msg, rev, cents, day="2026-01-20"):
        self.conn.execute("INSERT INTO incoming VALUES (?, 'NW1', ?, 'delft', ?, ?)", (msg, rev, cents, day))

    def booked(self):
        return self.conn.execute("SELECT SUM(cents) FROM entries").fetchone()[0]

    def test_once_and_on_the_statement(self):
        self.message("MS-1", 1, 300)
        book.run(self.conn, "2026-01-21", store.next_id)
        book.run(self.conn, "2026-01-22", store.next_id)
        self.assertEqual(self.booked(), -300)
        self.assertEqual(statement.close(self.conn, "2026-01-26"), ["SM-delft-20260119"])
