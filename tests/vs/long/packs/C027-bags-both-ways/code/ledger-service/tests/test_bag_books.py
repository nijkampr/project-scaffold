import unittest

from ledger_service.bag_books import book, store


class BagBooksTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)

    def came(self, ref, kind, bags, cents):
        self.conn.execute("INSERT INTO incoming VALUES (?, 'BG1000001', 'utr', ?, ?, ?, '2026-01-20')", (ref, kind, bags, cents))

    def booked(self):
        return [tuple(r) for r in self.conn.execute("SELECT account, cents FROM entries ORDER BY account")]

    def test_a_paper_bag_is_sold_and_a_cool_bag_lent(self):
        self.came("BC-1", "paper", 2, 50)
        self.came("BC-2", "cool", 1, 100)
        book.run(self.conn, "2026-01-21", 15)
        self.assertEqual(self.booked(), [("held", 100), ("income", 20), ("levy", 30)])
        self.assertEqual(book.run(self.conn, "2026-01-22", 15), [])


if __name__ == "__main__":
    unittest.main()
