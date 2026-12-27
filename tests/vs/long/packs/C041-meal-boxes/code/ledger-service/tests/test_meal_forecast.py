import unittest

from ledger_service.meal_forecast import forecast, store


class MealForecastTest(unittest.TestCase):
    def test_four_take_twice_as_much(self):
        conn = store.connect(":memory:")
        self.addCleanup(conn.close)
        forecast.recipe(conn, "curry", 2, "I-1", 1, "2026-01-01")
        forecast.order(conn, "ML-1", "curry", 4, "2026-01-22")
        forecast.order(conn, "ML-2", "curry", 2, "2026-01-23", "cancelled")
        forecast.run(conn, "2026-01-22")
        self.assertEqual([tuple(r) for r in conn.execute("SELECT * FROM forecast")], [("2026-01-22", "I-1", 2)])


if __name__ == "__main__":
    unittest.main()
