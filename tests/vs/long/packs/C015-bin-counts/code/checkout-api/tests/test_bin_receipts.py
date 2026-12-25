import unittest

from checkout_api.bin_receipts import goods, store


class BinReceiptsTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)
        self.conn.execute("INSERT INTO labels VALUES ('871001', 'SKU-1', 1)")

    def test_goods_are_put_away_once(self):
        goods.take(self.conn, {"id": "GI-1", "hall": "utr", "bin": "A-01", "label": "871001", "qty": 6,
                               "at": "2026-01-20T08:00:00Z"})
        self.assertEqual((goods.put(self.conn, "2026-01-21"), goods.put(self.conn, "2026-01-22")), (1, 0))
        self.assertEqual(self.conn.execute("SELECT pieces FROM shelf").fetchone()[0], 6)


if __name__ == "__main__":
    unittest.main()
