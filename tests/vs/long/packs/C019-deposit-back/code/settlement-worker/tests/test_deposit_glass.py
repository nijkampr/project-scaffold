import unittest

from settlement_worker.deposit_glass import intake, store


class DepositGlassTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)

    def send(self, msg, count, kind="glass"):
        return intake.take(self.conn, {"msg": msg, "depot": "utrecht", "machine": "M-U1", "sack": "Z-1", "kind": kind,
                                       "count": count, "at": "2026-01-20T20:00:00Z"})

    def test_glass_only_and_once(self):
        self.assertEqual([self.send("SK-1", 12), self.send("SK-1", 12), self.send("SK-2", 6, "can")], [True, False, False])
        self.assertEqual(self.conn.execute("SELECT SUM(bottles) FROM lots").fetchone()[0], 12)

if __name__ == "__main__":
    unittest.main()
