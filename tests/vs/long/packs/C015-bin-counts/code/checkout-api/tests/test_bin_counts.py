import unittest

from checkout_api.bin_counts import close, store, take


class BinCountsTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)
        self.conn.executemany("INSERT INTO labels VALUES (?, ?, ?)", [("871001", "SKU-1", 1), ("871002", "SKU-1", 12)])
        self.conn.execute("INSERT INTO stock VALUES ('utr', 'A-01', 'SKU-1', 10)")

    def line(self, ident, qty, label="871001", at="2026-01-20T22:10:00Z"):
        return take.take(self.conn, {"line": ident, "round": "R1", "hall": "utr", "bin": "A-01", "label": label, "qty": qty,
                                     "at": at})

    def stock(self):
        return self.conn.execute("SELECT free FROM stock").fetchone()[0]

    def test_the_stock_becomes_what_was_counted(self):
        self.line("BC-1", 8)
        self.assertEqual(close.run(self.conn, "2026-01-21"), ["BC-1"])
        self.assertEqual((self.stock(), self.conn.execute("SELECT diff FROM counts").fetchone()[0]), (8, -2))
        self.assertEqual(close.run(self.conn, "2026-01-22"), [])

    def test_a_line_that_comes_twice_is_taken_once(self):
        self.assertEqual(self.line("BC-1", 8), "BC-1")
        self.assertIsNone(self.line("BC-1", 8))

    def test_a_label_nobody_knows(self):
        self.assertIsNone(self.line("BC-1", 8, label="999"))


if __name__ == "__main__":
    unittest.main()
