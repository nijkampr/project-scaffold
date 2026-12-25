import unittest

from checkout_api.crate_deposits import charge, store

RATES = {"big": 250, "small": 150}


class CrateDepositsTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)

    def test_a_deposit_has_the_amount_of_its_day(self):
        row = charge.charge(self.conn, "TC10000001", "delft", "big", 2, "2026-01-12T10:00:00Z", RATES)
        self.assertEqual((row["crates"], row["cents_each"], row["day"]), (2, 250, "2026-01-12"))

    def test_an_order_is_charged_once_per_size(self):
        for size in ("big", "small", "big"):
            charge.charge(self.conn, "TC10000001", "delft", size, 1, "2026-01-12T10:00:00Z", RATES)
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM deposits").fetchone()[0], 2)


if __name__ == "__main__":
    unittest.main()
