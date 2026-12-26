import unittest

from ledger_service.bill_books import book, store


class BillBooks(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")

    def came(self, invoice, cents=500, day="2026-01-15", account="BA-1"):
        self.conn.execute("INSERT INTO incoming (invoice, account, cents, issued_on) VALUES (?, ?, ?, ?)",
                          (invoice, account, cents, day))

    def booked(self):
        return [tuple(r) for r in self.conn.execute("SELECT ref, cents FROM entries ORDER BY ref")]

    def test_an_invoice_is_booked_once(self):
        self.came("INV-1")
        book.run(self.conn, "2026-01-15")
        self.assertEqual(book.run(self.conn, "2026-01-16"), [])
        self.assertEqual(self.booked(), [("INV-1", 500)])


if __name__ == "__main__":
    unittest.main()
