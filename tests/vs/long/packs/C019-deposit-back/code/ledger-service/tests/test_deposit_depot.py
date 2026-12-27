import unittest

from ledger_service.deposit_depot import intake, store


class DepositDepotTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)

    def send(self, msg, count, **more):
        return intake.take(self.conn, dict({"msg": msg, "depot": "utrecht", "machine": "M-U1", "sack": "Z-1", "kind": "bottle",
                                            "count": count, "at": "2026-01-20T20:00:00Z"}, **more))

    def test_a_count_once(self):
        self.assertEqual([self.send("SK-1", 12), self.send("SK-1", 12)], [True, False])
        self.assertEqual(self.conn.execute("SELECT SUM(containers) FROM counts").fetchone()[0], 12)

    def test_the_old_line_counts_in_crates(self):
        self.send("SK-1", 2, per=24)
        self.assertEqual(self.conn.execute("SELECT containers FROM counts").fetchone()[0], 48)

if __name__ == "__main__":
    unittest.main()
