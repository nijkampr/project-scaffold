import unittest

from ledger_service.subst_tally import count, store


class SubstTallyTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)

    def test_the_day_before(self):
        for seq, packs, at in ((1, 3, "2026-01-20T09:00:00Z"), (2, -1, "2026-01-20T10:00:00Z"),
                               (3, 4, "2026-01-21T01:00:00Z")):
            self.conn.execute("INSERT INTO movements VALUES (?, 'PK-1', 'yoghurt-1kg', ?, ?)", (seq, packs, at))
        self.assertEqual(count.run(self.conn, "2026-01-21"), 1)
        self.assertEqual([tuple(r) for r in self.conn.execute("SELECT * FROM totals")], [("2026-01-20", "yoghurt-1kg", 2)])


if __name__ == "__main__":
    unittest.main()
