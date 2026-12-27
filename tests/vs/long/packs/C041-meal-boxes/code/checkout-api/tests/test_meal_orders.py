import unittest

from checkout_api.meal_orders import orders, store

PRICES = {"stew": {"2": 1495, "4": 2645}}


class MealOrdersTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)

    def test_a_box_has_its_price(self):
        self.assertEqual(orders.place(self.conn, "ML-1", "stew", 2, "2026-01-22", "2026-01-20T10:00:00Z", PRICES), 1495)
        self.assertEqual(orders.place(self.conn, "ML-2", "stew", 4, "2026-01-22", "2026-01-20T10:00:00Z", PRICES), 2645)

    def test_an_order_that_comes_twice_is_taken_once(self):
        orders.place(self.conn, "ML-1", "stew", 2, "2026-01-22", "2026-01-20T10:00:00Z", PRICES)
        self.assertIsNone(orders.place(self.conn, "ML-1", "stew", 2, "2026-01-22", "2026-01-20T10:00:00Z", PRICES))


if __name__ == "__main__":
    unittest.main()
