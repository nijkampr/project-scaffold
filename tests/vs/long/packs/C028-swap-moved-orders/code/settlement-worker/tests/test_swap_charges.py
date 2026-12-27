import os
import sqlite3
import tempfile
import unittest

from settlement_worker.swap_charges import run, send, store

PRICE = {"A": 150, "B": 250, "C": 400}
# the store of swap_moves, the columns this module reads
ORDERS = """
CREATE TABLE orders (order_no TEXT PRIMARY KEY, day TEXT, ordered_door TEXT, door TEXT, zone TEXT, hall TEXT, paid_cents INTEGER,
                     ordered_hall TEXT, bill_door TEXT);
CREATE TABLE moves (id TEXT PRIMARY KEY, msg TEXT, order_no TEXT, door TEXT, zone TEXT, state TEXT, taken_at TEXT);
"""


class SwapChargesTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.orders = os.path.join(folder.name, "o.db")
        conn = sqlite3.connect(self.orders)
        conn.executescript(ORDERS)
        conn.execute("INSERT INTO orders (order_no, paid_cents, ordered_hall) VALUES ('SO-1', 150, 'utr')")
        conn.execute("INSERT INTO moves VALUES ('MV-1', 'SW-1', 'SO-1', '3512AB-4', 'B', 'done', '2026-01-20T10:00:00Z')")
        conn.commit()
        conn.close()

    def test_the_difference_is_charged_once(self):
        self.assertEqual(len(run.run(self.conn, self.orders, "2026-01-21", PRICE)), 1)
        self.assertEqual(self.conn.execute("SELECT cents FROM charges").fetchone()[0], 100)
        self.assertEqual(run.run(self.conn, self.orders, "2026-01-22", PRICE), [])
        self.assertEqual(send.send(self.conn, "2026-01-26"), (1, 100))


if __name__ == "__main__":
    unittest.main()
