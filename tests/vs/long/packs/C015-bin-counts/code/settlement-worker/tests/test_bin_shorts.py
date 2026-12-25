import unittest

from settlement_worker.bin_shorts import run, store


class BinShortsTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)
        self.conn.execute("INSERT INTO prices VALUES ('SKU-1', 150)")

    def pick(self, ident, wanted, picked):
        self.conn.execute("INSERT INTO picks (id, order_no, sku, hall, bin, wanted, picked, at) VALUES (?, 'TB1', 'SKU-1', "
                          "'utr', 'A-01', ?, ?, '2026-01-20T07:00:00Z')", (ident, wanted, picked))

    def test_money_back_for_what_was_not_there(self):
        self.pick("PK-1", 3, 1)
        self.pick("PK-2", 2, 2)
        self.assertEqual(run.run(self.conn, "2026-01-21"), ["NF-1"])
        self.assertEqual(self.conn.execute("SELECT cents FROM refunds").fetchone()[0], 300)
        self.assertEqual(run.run(self.conn, "2026-01-22"), [])

    def test_two_lines_of_the_same_goods(self):
        self.pick("PK-1", 1, 0)
        self.pick("PK-2", 2, 1)
        self.assertEqual(len(run.run(self.conn, "2026-01-21")), 2)


if __name__ == "__main__":
    unittest.main()
