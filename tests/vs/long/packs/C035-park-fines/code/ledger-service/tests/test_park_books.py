import unittest

from ledger_service.park_books import book, statement, store


class BooksTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)
        self.conn.execute("INSERT INTO incoming VALUES ('PC-1', 'PN-1', 'veldhof', 7000, 1000, '2026-01-27')")

    def balance(self):
        return self.conn.execute("SELECT SUM(cents) FROM entries").fetchone()[0]

    def test_a_charge_is_booked_once_with_its_fee(self):
        self.assertEqual(len(book.run(self.conn, "2026-01-28")), 2)
        self.assertEqual(book.run(self.conn, "2026-01-29"), [])
        self.assertEqual(self.balance(), 8000)

    def test_a_fine_that_is_withdrawn_is_given_back(self):
        book.run(self.conn, "2026-01-28")
        self.conn.execute("INSERT INTO decisions VALUES ('PD-1', 'PN-1', 'withdrawn', 0, '2026-01-28')")
        book.run(self.conn, "2026-01-29")
        self.assertEqual(self.conn.execute("SELECT SUM(cents) FROM entries WHERE kind != 'fee'").fetchone()[0], 0)

    def test_a_statement_per_account(self):
        book.run(self.conn, "2026-01-28")
        self.assertEqual(statement.run(self.conn, "2026-02-02"), ["PS-veldhof-20260126"])


if __name__ == "__main__":
    unittest.main()
