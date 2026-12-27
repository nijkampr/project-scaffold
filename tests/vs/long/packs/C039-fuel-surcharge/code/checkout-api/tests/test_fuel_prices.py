import unittest

from checkout_api.fuel_prices import intake, store


class Test(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)

    def test_a_figure_is_one_row_a_week(self):
        intake.take(self.conn, {"week": "2026-01-19", "milli": 1683})
        intake.take(self.conn, {"week": "2026-01-19", "milli": 1691})
        self.assertEqual([tuple(r)[:2] for r in self.conn.execute("SELECT * FROM prices")], [("2026-01-19", 1691)])

if __name__ == "__main__":
    unittest.main()
