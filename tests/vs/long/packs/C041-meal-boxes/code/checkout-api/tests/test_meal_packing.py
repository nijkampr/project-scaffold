import unittest

from checkout_api.meal_packing import intake, pick, store


class MealPackingTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)
        intake.product(self.conn, "I-1", "rice")
        intake.recipe(self.conn, "curry", 2, "I-1", 1, "2026-01-01")

    def test_four_take_twice_as_much(self):
        intake.order(self.conn, "ML-1", "curry", 4, "2026-01-22")
        pick.plan(self.conn, "2026-01-22", "2026-01-21T20:00:00Z")
        self.assertEqual(store.level(self.conn, "I-1"), -2)

    def test_what_is_not_there_goes_back(self):
        intake.order(self.conn, "ML-1", "curry", 2, "2026-01-22")
        pick.plan(self.conn, "2026-01-22", "2026-01-21T20:00:00Z")
        self.assertEqual(pick.miss(self.conn, "ML-1", "rice", "2026-01-22", "2026-01-22T07:00:00Z"), "I-1")
        self.assertEqual(store.level(self.conn, "I-1"), 0)

    def test_a_line_that_has_ended(self):
        intake.recipe(self.conn, "curry", 2, "I-1", 1, "2026-01-01", "2026-01-22")
        intake.order(self.conn, "ML-1", "curry", 2, "2026-01-22")
        pick.plan(self.conn, "2026-01-22", "2026-01-21T20:00:00Z")
        self.assertEqual(store.level(self.conn, "I-1"), 0)


if __name__ == "__main__":
    unittest.main()
