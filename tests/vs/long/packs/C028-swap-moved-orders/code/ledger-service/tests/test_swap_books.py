import os
import sqlite3
import tempfile
import unittest

from ledger_service.swap_books import book, store

# the store of swap_charges, the columns this module reads
CHARGES = """
CREATE TABLE charges (id TEXT PRIMARY KEY, hall TEXT, order_no TEXT, cents INTEGER, made_on TEXT);
CREATE TABLE write_offs (charge TEXT PRIMARY KEY, cents INTEGER, day TEXT);
"""


class SwapBooksTest(unittest.TestCase):
    def test_a_charge_is_booked_once(self):
        conn = store.connect(":memory:")
        self.addCleanup(conn.close)
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        path = os.path.join(folder.name, "c.db")
        charges = sqlite3.connect(path)
        charges.executescript(CHARGES)
        charges.execute("INSERT INTO charges VALUES ('ZC-1', 'utr', 'SO-1', 100, '2026-01-21')")
        charges.commit()
        charges.close()
        self.assertEqual(len(book.book(conn, path, "2026-01-21")), 1)
        self.assertEqual(book.book(conn, path, "2026-01-22"), [])


if __name__ == "__main__":
    unittest.main()
