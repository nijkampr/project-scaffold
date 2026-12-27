import unittest

from ledger_service.meal_books import book, store


class MealBooksTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)

    def cents(self):
        return [r["cents"] for r in self.conn.execute("SELECT cents FROM entries ORDER BY id")]

    def test_a_row_is_booked_once(self):
        book.take(self.conn, "SH-1", "ML-1", "I-1", "akkerhof", 180, "share", "2026-01-21")
        book.book(self.conn, "2026-01-22")
        book.book(self.conn, "2026-01-23")
        self.assertEqual(self.cents(), [180])

    def test_the_statement_of_a_week(self):
        book.take(self.conn, "SH-1", "ML-1", "I-1", "akkerhof", 180, "share", "2026-01-21")
        book.book(self.conn, "2026-01-22")
        self.assertEqual(book.statement(self.conn, "2026-01-26"), ["ST-akkerhof-20260119"])


if __name__ == "__main__":
    unittest.main()
