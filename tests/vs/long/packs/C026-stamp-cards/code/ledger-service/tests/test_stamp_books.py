import unittest

from ledger_service.stamp_books import book, statement, store


class StampBooksTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)

    def came(self, ref, cents=100, day="2026-01-20", shop="delft"):
        self.conn.execute("INSERT INTO incoming VALUES (?, 'sale', ?, 'TZ1', ?, ?)", (ref, shop, cents, day))

    def test_what_came_in_is_booked_once(self):
        self.came("SB-1")
        self.assertEqual(len(book.run(self.conn, "2026-01-21")), 1)
        self.assertEqual(book.run(self.conn, "2026-01-22"), [])

    def test_a_statement_per_shop(self):
        self.came("SB-1")
        self.came("SB-2", 200, shop="breda")
        book.run(self.conn, "2026-01-21")
        self.assertEqual(statement.close(self.conn, "2026-01-26"), ["ST-breda-20260119", "ST-delft-20260119"])


if __name__ == "__main__":
    unittest.main()
