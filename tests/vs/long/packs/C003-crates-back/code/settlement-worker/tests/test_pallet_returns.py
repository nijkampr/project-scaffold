import unittest

from settlement_worker.pallet_returns import credit, store


class PalletReturnsTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)

    def arrive(self, number, day):
        self.conn.execute("INSERT INTO arrivals VALUES (?, ?, 'in-1', 'veldhof', 4, ?)",
                          ("PL-%d" % number, number, day + "T08:00:00Z"))

    def test_a_credit_per_arrival(self):
        self.arrive(11, "2026-02-23")
        self.arrive(12, "2026-02-24")
        self.assertEqual([(r["arrival"], r["cents"]) for r in credit.run(self.conn, "2026-02-24")], [("PL-11", 3400)])
        self.assertEqual([r["arrival"] for r in credit.run(self.conn, "2026-02-25")], ["PL-12"])


if __name__ == "__main__":
    unittest.main()
