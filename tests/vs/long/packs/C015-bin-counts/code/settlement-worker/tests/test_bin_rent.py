import unittest

from settlement_worker.bin_rent import charge, store


class BinRentTest(unittest.TestCase):
    def test_a_bin_is_one_rent(self):
        conn = store.connect(":memory:")
        self.addCleanup(conn.close)
        conn.executemany("INSERT INTO places VALUES ('utr', 'A-01', ?, ?)", [("SKU-1", "delft"), ("SKU-2", "breda")])
        self.assertEqual((charge.run(conn, "2026-01-26", 35), charge.run(conn, "2026-01-26", 35)), (1, 0))
        self.assertEqual([tuple(row) for row in conn.execute("SELECT shop, cents FROM rent")], [("delft", 35)])


if __name__ == "__main__":
    unittest.main()
