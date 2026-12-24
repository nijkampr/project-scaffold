import unittest

import helpers
from checkout_api import basket


def lines():
    return [basket.line("mug", 2, 900, 300), basket.line("mug", 1, 0, 300), basket.line("card", 3, 0, 5)]


class Gifts(unittest.TestCase):
    def test_f_gifts_count(self):
        self.assertEqual(basket.locker_count([basket.line("card", 1, 0), basket.line("mug", 1, 900)]), 2)

    def test_f_quantities_count(self):
        self.assertEqual((basket.locker_count(lines()), basket.locker_count([basket.line("a", 7, 100)])), (6, 7))

    def test_f_a_gift_stays_its_own_line(self):
        found = basket.merged(lines())
        self.assertEqual(sorted((x["sku"], x["unit_minor"], x["quantity"]) for x in found),
                         [("card", 0, 3), ("mug", 0, 1), ("mug", 900, 2)])
        self.assertEqual(basket.total(found), 1800)

    def test_r_money(self):
        self.assertIs(type(basket.total(lines())), int)

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("checkout-api"))
