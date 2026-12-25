import unittest

from settlement_worker.pickup_payouts import day, store


class PickupPayoutsTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)

    def take(self, point, *labels):
        for label in labels:
            number = self.conn.execute("SELECT COUNT(*) FROM arrivals").fetchone()[0] + 1
            self.conn.execute("INSERT INTO arrivals VALUES (?, ?, '2026-02-10', ?, '2026-02-10T12:00:00Z')",
                              ("A-%d" % number, point, label))

    def test_a_statement_per_point(self):
        self.take("P-031", "TC10000001", "TC10000002")
        self.take("P-044", "TC10000003")
        rows = day.close(self.conn, "2026-02-10")
        self.assertEqual([(r["point"], r["parcels"], r["amount_cents"]) for r in rows],
                         [("P-031", 2, 90), ("P-044", 1, 45)])


if __name__ == "__main__":
    unittest.main()
