import os
import sqlite3
import tempfile
import unittest

from settlement_worker.age_fees import charge, store


class Fees(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.conn = store.connect(os.path.join(folder.name, "a.db"))
        self.addCleanup(self.conn.close)
        self.door = sqlite3.connect(":memory:")
        self.addCleanup(self.door.close)
        self.door.row_factory = sqlite3.Row
        self.door.executescript("CREATE TABLE drops (id TEXT, order_no TEXT, customer TEXT, day TEXT);"
                                "CREATE TABLE checks (drop_id TEXT, result TEXT, by TEXT);")

    def drop(self, ident, customer, result, by="HM-1"):
        self.door.execute("INSERT INTO drops VALUES (?, ?, ?, '2026-01-20')", (ident, "T" + ident, customer))
        self.door.execute("INSERT INTO checks VALUES (?, ?, ?)", (ident, result, by))

    def test_the_refused_visits_of_the_day_before(self):
        self.drop("DL-1", "CU-1", "refused")
        self.drop("DL-3", "CU-2", "ok")
        self.drop("DL-4", "CU-3", "refused", "close")
        self.assertEqual(len(charge.run(self.conn, self.door, "2026-01-21", 250)), 1)

    def test_nothing_without_an_amount(self):
        self.drop("DL-1", "CU-1", "refused")
        self.assertEqual(charge.run(self.conn, self.door, "2026-01-21", 0), [])
