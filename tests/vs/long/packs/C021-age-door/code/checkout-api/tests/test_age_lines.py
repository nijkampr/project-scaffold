import os
import tempfile
import unittest

from checkout_api.age_lines import lines, store


class Lines(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.conn = store.connect(os.path.join(folder.name, "a.db"))
        self.addCleanup(self.conn.close)

    def add(self, sku, aisle, min_age, drop="DL-1"):
        self.conn.execute("INSERT OR IGNORE INTO drops VALUES (?, 'TA1', 'CU-1', 'in-1', 'R-1', '3511AA-1', '2026-01-21')", (drop,))
        self.conn.execute("INSERT INTO articles VALUES (?, 'x', ?, ?, 100, 33, 'cl')", (sku, aisle, min_age))
        self.conn.execute("INSERT INTO items VALUES (?, ?, 1)", (drop, sku))

    def test_only_what_has_an_age_is_listed(self):
        self.add("A1", "beer", 18)
        self.add("A2", "bread", 0)
        self.add("A3", "wine", None)
        self.assertEqual([skus for _, skus in lines.of_day(self.conn, "2026-01-21")], [["A1", "A3"]])
