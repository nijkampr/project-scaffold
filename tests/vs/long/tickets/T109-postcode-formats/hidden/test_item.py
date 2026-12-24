import glob
import os
import re
import unittest

import helpers
from checkout_api import addresses


class German(unittest.TestCase):
    def test_f_five_digits(self):
        self.assertEqual(addresses.postcode("de", "10115"), "10115")

    def test_f_a_d_prefix_is_dropped(self):
        self.assertEqual((addresses.postcode("de", "D-10115"),
                          addresses.normalise("de", {"postcode": "D-80331", "house": "4"})["postcode"]),
                         ("10115", "80331"))

    def test_f_four_digits_are_refused(self):
        for text in ("1011", "D-1011", "101150"):
            with self.assertRaises(ValueError, msg=text):
                addresses.postcode("de", text)

    def test_f_other_markets_unchanged(self):
        self.assertEqual((addresses.postcode("nl", "1234ab"), addresses.postcode("be", "1000")), ("1234AB", "1000"))
        for market, text in (("be", "D-1000"), ("fr", "D-75001"), ("nl", "D-1234AB")):
            with self.assertRaises(ValueError, msg=market):
                addresses.postcode(market, text)

    def test_r_fixtest(self):
        found = []
        for path in glob.glob(os.path.join(helpers.repo("checkout-api"), "tests", "**", "*.py"), recursive=True):
            with open(path, encoding="utf-8") as handle:
                found += re.findall(r"def (test_t109_\w*)", handle.read())
        self.assertTrue(found)

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("checkout-api"))
