import unittest

import helpers
from checkout_api import basket, pricing


class FrenchThreshold(unittest.TestCase):
    def test_f_the_amount_itself_is_free(self):
        self.assertEqual(pricing.shipping_for("fr", 7500, 500), 0)
        self.assertEqual(pricing.shipping_for("fr", 9000, 500), 0)

    def test_f_below_the_agreed_amount_pays(self):
        self.assertEqual(pricing.shipping_for("fr", 7499, 500), 495)
        self.assertEqual(pricing.shipping_for("fr", 6000, 500), 495)

    def test_f_the_other_markets_stay(self):
        for market, free in (("nl", 5000), ("be", 6000), ("de", 6000), ("it", 10000)):
            self.assertEqual((pricing.shipping_for(market, free, 500), pricing.shipping_for(market, free - 1, 500)),
                             (0, 495), market)

    def test_r_money(self):
        found = pricing.breakdown([basket.line("a", 3, 2499, 100)], "fr")
        self.assertTrue(all(type(found[k]) is int for k in ("goods", "discount", "shipping", "gross", "tax")))
        self.assertEqual(found["gross"], found["goods"] - found["discount"] + found["shipping"])

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("checkout-api"))
