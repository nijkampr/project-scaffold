import unittest

from checkout_api.loyal_spend import store, take

SETTINGS = {"min_points": 0}


class LoyalSpendTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)

    def ask(self, req, cart="CART-1", points=100, settings=SETTINGS):
        return take.take(self.conn, {"req": req, "account": "LA-1", "cart": cart, "points": points,
                                     "at": "2026-01-20T10:00:00Z"}, settings)

    def test_a_request_that_comes_twice_is_taken_once(self):
        self.assertIsNotNone(self.ask("RQ-1"))
        self.assertIsNone(self.ask("RQ-1"))

    def test_a_basket_has_one_discount(self):
        self.assertIsNotNone(self.ask("RQ-1"))
        self.assertIsNone(self.ask("RQ-2"))

    def test_too_few_takes_nothing(self):
        self.assertIsNone(self.ask("RQ-1", points=50, settings={"min_points": 100}))
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM spends").fetchone()[0], 0)


if __name__ == "__main__":
    unittest.main()
