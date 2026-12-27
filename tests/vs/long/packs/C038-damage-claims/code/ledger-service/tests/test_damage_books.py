import sqlite3
import unittest

from ledger_service.damage_books import book, statement, store


class Books(unittest.TestCase):
    def setUp(self):
        self.conn, self.claims = store.connect(":memory:"), sqlite3.connect(":memory:")
        self.claims.row_factory = sqlite3.Row
        self.claims.execute("CREATE TABLE claims (id, report, carrier, cents, day, state, sent_on, corrects, who)")
        self.claims.execute("INSERT INTO claims VALUES ('DC-1', 'DR-1', 'brandts', 400, '2026-01-20', 'open', NULL, NULL, "
                            "'run')")

    def test_a_claim_is_booked_once(self):
        self.assertEqual(len(book.run(self.conn, self.claims, None, "2026-01-21")), 1)
        self.assertEqual(book.run(self.conn, self.claims, None, "2026-01-22"), [])

    def test_a_statement_for_the_week_before(self):
        book.run(self.conn, self.claims, None, "2026-01-21")
        self.assertEqual(statement.close(self.conn, "2026-01-26"), 1)


if __name__ == "__main__":
    unittest.main()
