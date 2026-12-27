import unittest

from settlement_worker.meal_shares import intake, share, store


class MealSharesTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)
        intake.product(self.conn, "I-1", "rice", "meelmolen", 90)
        intake.recipe(self.conn, "curry", 2, "I-1", 1, "2026-01-01")

    def rows(self):
        return [(r["order_id"], r["cents"]) for r in self.conn.execute("SELECT * FROM shares ORDER BY id")]

    def test_a_share_per_ingredient(self):
        intake.order(self.conn, "ML-1", "curry", 4, "2026-01-22")
        share.run(self.conn, "2026-01-22", "2026-01-21")
        share.run(self.conn, "2026-01-22", "2026-01-21")
        self.assertEqual(self.rows(), [("ML-1", 180)])

    def test_a_cancelled_order(self):
        intake.order(self.conn, "ML-1", "curry", 2, "2026-01-22", "cancelled")
        self.assertEqual(share.run(self.conn, "2026-01-22", "2026-01-21"), [])


if __name__ == "__main__":
    unittest.main()
