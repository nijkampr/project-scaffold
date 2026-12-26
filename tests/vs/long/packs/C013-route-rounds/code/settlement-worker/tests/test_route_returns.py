import unittest

from settlement_worker.route_returns import charge, store


class ReturnsTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)
        self.conn.execute("INSERT INTO backs VALUES ('SP-1', 'TV000001', '2026-01-21')")

    def test_a_fee_once(self):
        self.assertEqual(charge.run(self.conn, "2026-01-22", 450), ["RC-1"])
        self.assertEqual(charge.run(self.conn, "2026-01-23", 450), [])

    def test_the_debit(self):
        charge.run(self.conn, "2026-01-22", 450)
        self.assertEqual(charge.collect(self.conn, "2026-01-28"), 1)


if __name__ == "__main__":
    unittest.main()
