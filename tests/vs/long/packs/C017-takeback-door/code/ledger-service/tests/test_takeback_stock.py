import unittest

from ledger_service.takeback_stock import sort, store

class StockTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)

    def scanned(self, ident, order, day="2026-01-20"):
        self.conn.execute("INSERT INTO scans VALUES (?, ?, 'A-101', 1, ?, ?)", (ident, order, day, day + "T20:00:00Z"))

    def said(self, order, reason):
        self.conn.execute("INSERT INTO reasons VALUES (?, ?, 'A-101', 1, ?, '2026-01-20', '2026-01-20T11:00:00Z')",
                          ("GB-" + order, order, reason))

    def moves(self):
        return [tuple(r) for r in self.conn.execute("SELECT scan, kind, qty FROM moves ORDER BY id")]

    def test_bad_goods_are_written_off(self):
        for number, reason in enumerate(("damaged", "faulty", "wrong", "unwanted"), 1):
            self.scanned("HS-%d" % number, "OR%d" % number)
            self.said("OR%d" % number, reason)
        sort.run(self.conn, "2026-01-20")
        self.assertEqual([kind for _, kind, _ in self.moves()], ["writeoff", "writeoff", "restock", "restock"])
        self.assertEqual(sort.run(self.conn, "2026-01-20"), [])


if __name__ == "__main__":
    unittest.main()
