import unittest

from ledger_service.weigh_books import book, statement, store


class Books(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")

    def came(self, ref, grams, estimate, cents, price=2000):
        self.conn.execute("INSERT INTO incoming VALUES (?, 'WL-1', 'TW1', 'delft', ?, ?, ?, ?, '2026-01-20')",
                          (ref, price, grams, estimate, cents))

    def test_a_settlement_is_booked_once(self):
        self.came("WS-1", 450, 1000, -100)
        book.run(self.conn, "2026-01-20")
        self.assertEqual(book.run(self.conn, "2026-01-21"), [])
        self.assertEqual([tuple(r) for r in self.conn.execute("SELECT shop, kind, cents FROM entries")],
                         [("delft", "difference", -100)])

    def test_a_statement_per_shop(self):
        self.came("WS-1", 450, 1000, -100)
        book.run(self.conn, "2026-01-20")
        self.assertEqual(statement.close(self.conn, "2026-01-26"), ["WT-delft-20260119"])


if __name__ == "__main__":
    unittest.main()
