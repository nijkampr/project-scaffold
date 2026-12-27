import unittest

from ledger_service.vat_return import run, store
from ledger_service.vat_books import store as book_store


class ReturnTest(unittest.TestCase):
    def test_each_entry_once(self):
        conn, books = store.connect(":memory:"), book_store.connect(":memory:")
        self.addCleanup(conn.close)
        self.addCleanup(books.close)
        for ident, percent, cents, vat in (("VB-1", 9, 218, 18), ("VB-2", 21, -121, -21)):
            books.execute("INSERT INTO entries VALUES (?, 'VR-1', 'TV1', 'sale', 'delft', ?, ?, ?, '2026-01-20')",
                          (ident, percent, cents, vat))
        self.assertEqual(run.add(conn, books), 2)
        self.assertEqual(run.add(conn, books), 0)
        self.assertEqual([tuple(r) for r in conn.execute("SELECT box, cents, vat FROM figures ORDER BY box")],
                         [("high", -121, -21), ("low", 218, 18)])

if __name__ == "__main__":
    unittest.main()
