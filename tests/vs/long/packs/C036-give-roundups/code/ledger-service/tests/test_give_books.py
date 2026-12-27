import sqlite3
import unittest

from ledger_service.give_books import book, store


class Books(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.gifts = sqlite3.connect(":memory:")
        self.gifts.row_factory = sqlite3.Row
        self.addCleanup(self.conn.close)
        self.addCleanup(self.gifts.close)
        self.gifts.execute("CREATE TABLE gifts (order_no, shop, charity, cents, state, placed_at, deliver_on)")
        self.gifts.execute("INSERT INTO gifts VALUES ('TC1', 'delft', 'animal-rest', 40, 'ok', '2026-01-07T09:00:00Z', '2026-01-07')")

    def test_a_gift_is_booked_once(self):
        self.assertEqual(len(book.run(self.conn, self.gifts, "2026-01-08")), 1)
        self.assertEqual(book.run(self.conn, self.gifts, "2026-01-09"), [])
        self.assertEqual(tuple(self.conn.execute("SELECT * FROM totals").fetchone()), ("animal-rest", 40))


if __name__ == "__main__":
    unittest.main()
