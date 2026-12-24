import unittest

import helpers
from checkout_api import pricing, quote


class Threshold(unittest.TestCase):
    def test_f_a_market_with_its_own(self):
        self.assertEqual((pricing.free_from("nl"), quote.quote("nl", "card", 1000)["free_from_minor"]), (5000, 5000))

    def test_f_a_market_without_its_own(self):
        self.assertEqual((pricing.free_from("it"), quote.quote("it", "instant", 1000)["free_from_minor"]),
                         (10000, 10000))

    def test_f_a_refusal_as_before(self):
        found = quote.quote("de", "card", 99)
        self.assertEqual(found["problems"], ["too small"])
        self.assertNotIn("free_from_minor", found)

    def test_r_money(self):
        self.assertTrue(all(type(pricing.free_from(m)) is int for m in ("nl", "be", "de", "fr", "es", "it")))

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("checkout-api"))
