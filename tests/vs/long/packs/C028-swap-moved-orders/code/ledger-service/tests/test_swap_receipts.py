import os
import sqlite3
import tempfile
import unittest

from ledger_service.swap_receipts import make, store

# the store of swap_moves, the columns this module reads
ORDERS = """
CREATE TABLE orders (order_no TEXT PRIMARY KEY, day TEXT, ordered_door TEXT, door TEXT, zone TEXT, hall TEXT, paid_cents INTEGER,
                     ordered_hall TEXT, bill_door TEXT);
CREATE TABLE moves (id TEXT PRIMARY KEY, msg TEXT, order_no TEXT, door TEXT, zone TEXT, state TEXT, taken_at TEXT);
"""


class SwapReceiptsTest(unittest.TestCase):
    def test_one_receipt_at_the_address_of_the_order(self):
        conn = store.connect(":memory:")
        self.addCleanup(conn.close)
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        path = os.path.join(folder.name, "o.db")
        orders = sqlite3.connect(path)
        orders.executescript(ORDERS)
        orders.execute("INSERT INTO orders (order_no, day, ordered_door, door) VALUES ('SO-1', '2026-01-22', '3511AB-1', '3511AB-1')")
        orders.commit()
        orders.close()
        self.assertEqual(len(make.make(conn, path, "2026-01-23")), 1)
        self.assertEqual(make.make(conn, path, "2026-01-24"), [])
        self.assertEqual(conn.execute("SELECT door FROM receipts").fetchone()[0], "3511AB-1")


if __name__ == "__main__":
    unittest.main()
