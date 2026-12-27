import os
import sqlite3
import tempfile
import unittest

from settlement_worker.age_refunds import run, send, store


class Refunds(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.conn = store.connect(os.path.join(folder.name, "a.db"))
        self.addCleanup(self.conn.close)
        self.door = sqlite3.connect(":memory:")
        self.addCleanup(self.door.close)
        self.door.row_factory = sqlite3.Row
        self.door.execute("CREATE TABLE checks (drop_id TEXT, result TEXT)")

    def drop(self, ident, result, items):
        self.conn.execute("INSERT INTO drops VALUES (?, 'TA1', '2026-01-20')", (ident,))
        for sku, aisle, min_age, qty, cents in items:
            self.conn.execute("INSERT INTO items VALUES (?, ?, ?, ?, ?, ?)", (ident, sku, aisle, min_age, qty, cents))
        self.door.execute("INSERT INTO checks VALUES (?, ?)", (ident, result))

    def amounts(self):
        return [tuple(row) for row in self.conn.execute("SELECT drop_id, cents, state FROM refunds ORDER BY id")]

    def test_a_refused_drop_gets_the_goods_for_adults_back(self):
        self.drop("DL-1", "refused", [("A1", "beer", 18, 6, 110), ("B1", "bread", 0, 1, 250)])
        self.drop("DL-2", "ok", [("A2", "wine", 18, 1, 700)])
        run.run(self.conn, self.door, "2026-01-21")
        run.run(self.conn, self.door, "2026-01-22")
        self.assertEqual(self.amounts(), [("DL-1", 660, "open")])

    def test_open_refunds_are_sent_once(self):
        self.drop("DL-1", "refused", [("A1", "beer", 18, 1, 100)])
        run.run(self.conn, self.door, "2026-01-21")
        send.run(self.conn, "2026-01-26")
        self.assertEqual(send.run(self.conn, "2026-02-02"), [])
