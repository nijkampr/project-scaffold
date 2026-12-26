import unittest

from settlement_worker.bin_reorder import propose, store


class BinReorderTest(unittest.TestCase):
    def test_a_proposal_per_low_once(self):
        conn = store.connect(":memory:")
        self.addCleanup(conn.close)
        conn.execute("INSERT INTO shelf VALUES ('utr', 'A-01', 'SKU-1', 6, 40)")
        conn.execute("INSERT INTO lows VALUES ('BC-1', 'utr', 'A-01', 'SKU-1', 4, '2026-01-20T22:00:00Z')")
        self.assertEqual(propose.run(conn, "2026-01-21"), ["SO-1"])
        self.assertEqual(conn.execute("SELECT pieces FROM proposals").fetchone()[0], 36)
        self.assertEqual(propose.run(conn, "2026-01-22"), [])


if __name__ == "__main__":
    unittest.main()
