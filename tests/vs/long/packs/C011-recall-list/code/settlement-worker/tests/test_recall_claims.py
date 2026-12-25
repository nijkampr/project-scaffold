import unittest

from settlement_worker.recall_claims import claim, store


class ClaimTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)
        self.conn.execute("INSERT INTO articles VALUES ('A-101', 'tomato soup', 140, 8)")
        self.conn.execute("INSERT INTO recalls VALUES ('veenstra', 'Q-1', 'A-101', 1)")
        self.conn.execute("INSERT INTO counts VALUES ('CT-1', 'veenstra', 'Q-1', 'in-1', 'A-101', 'L1', 3, 'case', "
                          "'2026-01-21T08:00:00Z')")

    def test_the_claim_is_made_once(self):
        self.assertEqual(claim.make(self.conn, "2026-01-26"), ["CL-1001"])
        self.assertEqual(claim.make(self.conn, "2026-02-02"), [])
        self.assertEqual(tuple(self.conn.execute("SELECT packs, cents FROM claims").fetchone()), (24, 3360))

    def test_not_before_the_halls_are_done(self):
        self.conn.execute("UPDATE recalls SET counted = 0")
        self.assertEqual(claim.make(self.conn, "2026-01-26"), [])


if __name__ == "__main__":
    unittest.main()
