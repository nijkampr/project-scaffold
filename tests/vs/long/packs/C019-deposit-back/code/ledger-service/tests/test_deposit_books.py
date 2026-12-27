import unittest

from ledger_service.deposit_books import book, store


class DepositBooksTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)

    def came(self, payout, cents, state="sent"):
        self.conn.execute("INSERT INTO incoming VALUES (?, 'KL-000001', ?, ?, '2026-01-20')", (payout, cents, state))

    def test_each_payout_once(self):
        self.came("PO-1", 100)
        self.assertEqual(len(book.run(self.conn, "2026-01-21")), 1)
        self.assertEqual(book.run(self.conn, "2026-01-22"), [])

if __name__ == "__main__":
    unittest.main()
