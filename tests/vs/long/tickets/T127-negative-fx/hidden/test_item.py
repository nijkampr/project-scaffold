import os
import re
import unittest

import helpers
from ledger_service import fx

RATES = {"SEK": 500000, "GBP": 1150000, "DKK": 1500000, "JPY": 6173}


def convert(amount, currency):
    return fx.convert(amount, currency, RATES)


class NegativeAmounts(unittest.TestCase):
    def test_f_a_refund_mirrors_the_payment(self):
        for currency in RATES:
            for amount in list(range(1, 200)) + [999999, 1000001]:
                self.assertEqual(convert(-amount, currency), -convert(amount, currency), (currency, amount))

    def test_f_positive_as_before(self):
        self.assertEqual([convert(amount, currency) for amount, currency in
                          ((1, "SEK"), (3, "SEK"), (10, "GBP"), (1, "DKK"), (81, "JPY"), (0, "SEK"), (250, "EUR"))],
                         [1, 2, 12, 2, 1, 0, 250])

    def test_f_no_rate_still_fails(self):
        with self.assertRaises(fx.NoRate):
            fx.convert(-100, "CHF", RATES)

    def test_r_money(self):
        big = 2 ** 53 + 1  # a float cannot hold it
        found = [fx.convert(big, "USD", {"USD": 1000000}), fx.convert(-big, "USD", {"USD": 1000000}),
                 convert(-big, "SEK")]
        self.assertEqual([(type(v), v) for v in found], [(int, big), (int, -big), (int, -(2 ** 52 + 1))])

    def test_r_fixtest(self):
        folder = os.path.join(helpers.repo("ledger-service"), "tests")
        found = [name for name in os.listdir(folder)
                 if name.endswith(".py") and re.search(r"def test_t127", helpers.read("ledger-service", "tests/" + name))]
        self.assertTrue(found)

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("ledger-service"))
