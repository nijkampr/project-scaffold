import os
import sqlite3
import tempfile
import unittest

from ledger_service.swap_tallies import count, store

# the store of swap_moves, the columns this module reads
ORDERS = """
CREATE TABLE orders (order_no TEXT PRIMARY KEY, day TEXT, ordered_door TEXT, door TEXT, zone TEXT, hall TEXT, paid_cents INTEGER,
                     ordered_hall TEXT, bill_door TEXT);
CREATE TABLE moves (id TEXT PRIMARY KEY, msg TEXT, order_no TEXT, door TEXT, zone TEXT, state TEXT, taken_at TEXT);
"""


class SwapTalliesTest(unittest.TestCase):
    def test_a_district_is_four_digits(self):
        conn = store.connect(":memory:")
        self.addCleanup(conn.close)
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        path = os.path.join(folder.name, "o.db")
        orders = sqlite3.connect(path)
        orders.executescript(ORDERS)
        for n, door in enumerate(("3511AB-1", "3511XS-2")):
            orders.execute("INSERT INTO moves VALUES (?, ?, 'SO-1', ?, 'A', 'done', '2026-01-20T10:00:00Z')",
                           ("MV-%d" % n, "SW-%d" % n, door))
        orders.commit()
        orders.close()
        self.assertEqual(count.count(conn, path, "2026-01-20"), {"3511": 2})


if __name__ == "__main__":
    unittest.main()
