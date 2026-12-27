import unittest

from ledger_service.fuel_books import book, store


class Test(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)

    def incoming(self, line="FL-1", cents=320):
        self.conn.execute("INSERT INTO incoming VALUES (?, 'FR-1', 'utrecht', ?, '2026-01-20')", (line, cents))

    def test_a_line_is_money_out(self):
        self.incoming()
        book.book(self.conn, "2026-01-21")
        self.assertEqual(self.conn.execute("SELECT cents FROM entries").fetchone()[0], -320)

    def test_a_line_is_booked_once(self):
        self.incoming()
        book.book(self.conn, "2026-01-21")
        self.assertEqual(book.book(self.conn, "2026-01-22"), [])

if __name__ == "__main__":
    unittest.main()
