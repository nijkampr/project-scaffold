import unittest

from ledger_service.label_books import book, statement, store


class AccountsTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)

    def sent(self, msg, change="PH-1", day="2026-01-19", attempt=1, shop="leiden"):
        self.conn.execute("INSERT INTO feed VALUES (?, ?, 'SK-1', ?, ?, ?)", (msg, shop, change, attempt, day))

    def test_a_message_is_booked_once(self):
        self.sent("LM-1")
        self.sent("LM-2", "PH-2")
        self.assertEqual(len(book.run(self.conn, "2026-01-20", 2)), 2)
        self.assertEqual(book.run(self.conn, "2026-01-21", 2), [])

    def test_a_statement_per_shop_and_week(self):
        self.sent("LM-1")
        book.run(self.conn, "2026-01-20", 2)
        self.assertEqual(len(statement.close(self.conn, "2026-01-26")), 1)
        self.assertEqual(statement.close(self.conn, "2026-01-26"), [])


if __name__ == "__main__":
    unittest.main()
