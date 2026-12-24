import unittest

import helpers
from checkout_api import notifications


class ShippingParts(unittest.TestCase):
    def test_f_an_amount_that_divides_evenly(self):
        self.assertEqual((notifications.shipping_parts(900, 3), notifications.shipping_parts(495, 1),
                          notifications.shipping_parts(0, 2)), ([300, 300, 300], [495], [0, 0]))

    def test_r_money(self):
        got = [notifications.shipping_parts(amount, parcels)
               for amount, parcels in ((1000, 3), (995, 2), (9007199254740993, 2))]
        self.assertEqual(([sum(x) for x in got], {type(v) for x in got for v in x},
                          sorted(got[0]), sorted(got[1])),
                         ([1000, 995, 9007199254740993], {int}, [333, 333, 334], [497, 498]))

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("checkout-api"))
