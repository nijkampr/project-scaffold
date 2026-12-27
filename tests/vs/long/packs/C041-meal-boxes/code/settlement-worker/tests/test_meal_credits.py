import unittest

from settlement_worker.meal_credits import credit, intake, store


class MealCreditsTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)
        intake.product(self.conn, "I-1", "rice", 149)
        intake.recipe(self.conn, "curry", 2, "I-1", 2, "2026-01-01")

    def cents(self):
        return [r["cents"] for r in self.conn.execute("SELECT cents FROM credits ORDER BY id")]

    def test_the_packs_that_were_missing(self):
        intake.miss(self.conn, "ML-1", "curry", 2, "2026-01-22", "rice", 2, "I-1")
        credit.run(self.conn, "2026-01-22")
        credit.run(self.conn, "2026-01-22")
        self.assertEqual(self.cents(), [298])

    def test_paid_on_the_transfer_after(self):
        intake.miss(self.conn, "ML-1", "curry", 2, "2026-01-22", "rice", 1, "I-1")
        credit.run(self.conn, "2026-01-22")
        self.assertEqual(credit.pay(self.conn, "2026-01-26"), 1)


if __name__ == "__main__":
    unittest.main()
