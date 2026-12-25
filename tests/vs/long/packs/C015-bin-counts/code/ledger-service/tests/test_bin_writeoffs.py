import unittest

from ledger_service.bin_writeoffs import book, store


class BinWriteoffsTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)
        self.conn.executemany("INSERT INTO prices VALUES (?, ?, ?)", [("SKU-1", "delft", 100), ("SKU-2", "breda", 250)])
        self.conn.executemany("INSERT INTO places VALUES ('utr', ?, ?)", [("A-01", "SKU-1"), ("A-02", "SKU-2")])

    def line(self, ident, bin_, sku, diff, round_="R1"):
        self.conn.execute("INSERT INTO incoming VALUES (?, ?, 'utr', ?, ?, ?, '2026-01-20T22:00:00Z')",
                          (ident, round_, bin_, sku, diff))

    def booked(self):
        return [tuple(row) for row in self.conn.execute("SELECT shop, line, pieces, cents FROM entries ORDER BY line")]

    def test_a_loss_and_a_find(self):
        self.line("BC-1", "A-01", "SKU-1", -2)
        self.line("BC-2", "A-02", "SKU-2", 1)
        book.run(self.conn, "2026-01-21")
        self.assertEqual(self.booked(), [("delft", "BC-1", -2, -200), ("breda", "BC-2", 1, 250)])
        self.assertEqual(book.run(self.conn, "2026-01-22"), [])

    def test_no_difference_no_entry(self):
        self.line("BC-1", "A-01", "SKU-1", 0)
        self.assertEqual(book.run(self.conn, "2026-01-21"), [])


if __name__ == "__main__":
    unittest.main()
