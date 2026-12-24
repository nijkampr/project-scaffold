import glob
import os
import re
import unittest

import helpers
from checkout_api import quote


class Limit(unittest.TestCase):
    def test_f_too_small(self):
        self.assertEqual((quote.quote("de", "card", 99)["limit_minor"], quote.quote("nl", "card", 1)["limit_minor"]),
                         (100, 50))

    def test_f_too_large(self):
        self.assertEqual(quote.quote("de", "card", 700001)["limit_minor"], 700000)

    def test_f_a_good_order_has_none(self):
        for amount in (100, 700000):
            found = quote.quote("de", "card", amount)
            self.assertEqual(found["problems"], [])
            self.assertNotIn("limit_minor", found)

    def test_r_fixtest(self):
        found = []
        for path in glob.glob(os.path.join(helpers.repo("checkout-api"), "tests", "**", "*.py"), recursive=True):
            with open(path, encoding="utf-8") as handle:
                found += re.findall(r"def (test_t095_\w*)", handle.read())
        self.assertTrue(found)

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("checkout-api"))
