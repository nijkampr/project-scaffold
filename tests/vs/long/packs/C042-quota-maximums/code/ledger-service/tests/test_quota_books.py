import unittest

from ledger_service.quota_books import book, statement, store


class BooksTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)

    def come_in(self, ref, cents, source="picks"):
        self.conn.execute("INSERT INTO incoming VALUES (?, 'Q1', 'breda', ?, '2026-01-20', ?)", (ref, cents, source))

    def booked(self):
        return [tuple(r) for r in self.conn.execute("SELECT shop, kind, ref, cents FROM entries ORDER BY ref")]

    def test_a_refund_comes_off_the_account(self):
        self.come_in("QF-1", 319)
        book.run(self.conn, "2026-01-21")
        self.assertEqual(self.booked(), [("breda", "refund", "QF-1", -319)])

    def test_it_is_booked_once(self):
        self.come_in("QF-1", 319)
        book.run(self.conn, "2026-01-21")
        self.assertEqual(book.run(self.conn, "2026-01-22"), [])

    def test_a_statement_per_shop(self):
        self.come_in("QF-1", 319)
        book.run(self.conn, "2026-01-21")
        self.assertEqual(statement.close(self.conn, "2026-01-26"), [("breda", -319)])


if __name__ == "__main__":
    unittest.main()
