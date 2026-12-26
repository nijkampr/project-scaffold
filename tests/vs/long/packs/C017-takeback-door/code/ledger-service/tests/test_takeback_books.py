import unittest

from ledger_service.takeback_books import book, statement, store

class BooksTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)

    def came(self, ref, cents, sku="A-101", vat=9):
        self.conn.execute("INSERT OR IGNORE INTO products VALUES (?, 'x', ?)", (sku, vat))
        self.conn.execute("INSERT OR IGNORE INTO orders VALUES ('OR1', 'delft')")
        self.conn.execute("INSERT INTO incoming VALUES (?, 'OR1', ?, ?, '2026-01-20')", (ref, sku, cents))

    def booked(self):
        return [tuple(r) for r in self.conn.execute("SELECT shop, ref, cents, vat FROM entries ORDER BY id")]

    def test_a_refund_with_its_vat(self):
        self.came("GR-1", 218)
        book.run(self.conn, "2026-01-21")
        self.assertEqual(self.booked(), [("delft", "GR-1", -218, -18)])
        self.assertEqual(book.run(self.conn, "2026-01-21"), [])

    def test_a_statement_per_shop(self):
        self.came("GR-1", 218)
        book.run(self.conn, "2026-01-21")
        self.assertEqual(len(statement.close(self.conn, "2026-01-26")), 1)
        self.assertEqual(statement.close(self.conn, "2026-01-26"), [])


if __name__ == "__main__":
    unittest.main()
