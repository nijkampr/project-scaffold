import unittest

from checkout_api.loyal_earn import give, rules, store

SETTINGS = {"cents_per_point": 100, "double_from": "2026-01-17", "double_days": "saturday", "double_not": "venlo"}


class LoyalEarnTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)

    def delivery(self, order="TY1", part=1, account="LA-1", shop="delft", cents=2550, pointed=2550, day="2026-01-12"):
        return give.take(self.conn, {"order": order, "part": part, "account": account, "shop": shop, "cents": cents,
                                     "pointed_cents": pointed, "at": day + "T12:00:00Z"}, SETTINGS)

    def points(self):
        return [(r["order_no"], r["points"], r["base"]) for r in self.conn.execute("SELECT * FROM grants ORDER BY id")]

    def test_a_point_per_whole_euro_of_the_goods(self):
        self.delivery(cents=2999, pointed=1999)
        self.assertEqual(self.points(), [("TY1", 19, 19)])

    def test_a_guest_gets_none(self):
        self.assertIsNone(self.delivery(account=""))
        self.assertEqual(self.points(), [])


if __name__ == "__main__":
    unittest.main()
