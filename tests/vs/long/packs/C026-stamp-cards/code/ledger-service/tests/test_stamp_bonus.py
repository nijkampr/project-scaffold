import unittest

from ledger_service.stamp_bonus import book, statement, store


class StampBonusTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)
        self.conn.execute("INSERT INTO incoming VALUES ('SC-1', 'delft', 50, '2026-01-20')")

    def test_a_card_is_booked_once(self):
        self.assertEqual(len(book.run(self.conn, "2026-01-21")), 1)
        self.assertEqual(book.run(self.conn, "2026-01-22"), [])

    def test_a_statement_per_shop(self):
        book.run(self.conn, "2026-01-21")
        self.assertEqual(statement.close(self.conn, "2026-01-26"), ["BS-delft-20260119"])


if __name__ == "__main__":
    unittest.main()
