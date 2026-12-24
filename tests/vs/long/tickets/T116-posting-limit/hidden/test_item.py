import unittest

import helpers
from ledger_service import posting

BIGGEST = 3812500  # the largest real marketplace cash line


def outside(amount):
    return posting.outside_limits([("cash", amount)])


class CashLimit(unittest.TestCase):
    def test_f_money_out_is_limited_too(self):
        self.assertEqual(outside(-4200000), 1)

    def test_f_an_ordinary_line_passes(self):
        self.assertEqual((outside(100000), outside(-100000)), (0, 0))

    def test_d_the_biggest_real_booking_passes(self):
        self.assertEqual(outside(BIGGEST), 0)

    def test_d_not_more_than_a_tenth_above(self):
        self.assertEqual(outside(4200000), 1)

    def test_r_money(self):
        self.assertEqual([type(bound) for bounds in posting.LIMITS.values() for bound in bounds
                          if type(bound) is not int], [])

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("ledger-service"))
