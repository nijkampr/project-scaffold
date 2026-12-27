import unittest

from settlement_worker.deposit_scheme import claim, store

RATES = {"bottle": 25, "glass": 15}


class DepositSchemeTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)

    def count(self, ident, containers, day="2026-01-20", kind="bottle"):
        self.conn.execute("INSERT INTO counts VALUES (?, 'utrecht', ?, ?, ?)", (ident, kind, containers, day))

    def test_a_claim_per_day_and_kind(self):
        self.count("SK-1", 6)
        self.count("SK-2", 4)
        self.count("SK-3", 2, kind="glass")
        self.assertEqual(len(claim.run(self.conn, "2026-01-21", RATES)), 2)
        self.assertEqual([tuple(r) for r in self.conn.execute("SELECT kind, containers, cents FROM claims ORDER BY kind")],
                         [("bottle", 10, 250), ("glass", 2, 30)])
        self.assertEqual(claim.run(self.conn, "2026-01-22", RATES), [])

    def test_sent_once(self):
        self.count("SK-1", 6)
        claim.run(self.conn, "2026-01-21", RATES)
        self.assertEqual((claim.send(self.conn, "2026-01-23"), claim.send(self.conn, "2026-01-27")), (1, 0))

if __name__ == "__main__":
    unittest.main()
