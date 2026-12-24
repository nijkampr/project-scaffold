import json
import os
import unittest

import helpers
from checkout_api import basket, coupons, pricing

LINES = [basket.line("a", 1, 2000, 500)]


class ShippingCoupon(unittest.TestCase):
    def test_f_no_post(self):
        self.assertEqual(coupons.discount("shipping", 0, 2000), 0)
        self.assertEqual((pricing.breakdown(LINES, "nl", free_shipping=True)["shipping"],
                          pricing.breakdown(LINES, "nl")["shipping"]), (0, 495))

    def test_f_goods_are_still_paid(self):
        found = pricing.breakdown(LINES, "nl", free_shipping=True)
        self.assertEqual((found["goods"], found["discount"], found["gross"]), (2000, 0, 2000))

    def test_f_a_percent_above_the_cap(self):
        self.assertEqual((coupons.discount("percent", 8000, 10000), coupons.discount("percent", 5000, 10000),
                          coupons.discount("percent", 1000, 10000), coupons.discount("fixed", 8000, 10000)),
                         (5000, 5000, 1000, 8000))

    def test_r_money(self):
        for total in (1, 999, 10001):
            found = coupons.discount("percent", 9000, total)
            self.assertIs(type(found), int)
            self.assertEqual(found, (total * 5000 + 5000) // 10000)

    def test_r_settings(self):
        base = json.loads(helpers.read("checkout-api", "config/base.json"))
        self.assertEqual(base.get("coupons.max_percent_points"), 5000)
        folder = os.path.join(helpers.repo("checkout-api"), "config", "env")
        for name in os.listdir(folder):
            self.assertFalse(set(json.loads(helpers.read("checkout-api", "config/env/" + name))) - set(base), name)
        self.assertEqual(coupons.discount("percent", 8000, 10000, {"coupons.max_percent_points": 3000}), 3000)

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("checkout-api"))
