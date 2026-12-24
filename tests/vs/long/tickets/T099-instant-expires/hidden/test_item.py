import glob
import os
import re
import unittest

import helpers
from checkout_api.providers import instant


class Approval(unittest.TestCase):
    def test_f_fifteen_minutes_is_still_good(self):
        self.assertEqual([instant.approval_expired(1000, 1000 + s) for s in (95, 899, 900)], [False, False, False])

    def test_f_after_that_it_expires(self):
        self.assertTrue(instant.approval_expired(1000, 1901))

    def test_f_a_limit_that_is_passed_holds(self):
        self.assertEqual((instant.approval_expired(0, 90, limit_seconds=90),
                          instant.approval_expired(0, 91, limit_seconds=90)), (False, True))

    def test_r_fixtest(self):
        found = []
        for path in glob.glob(os.path.join(helpers.repo("checkout-api"), "tests", "**", "*.py"), recursive=True):
            with open(path, encoding="utf-8") as handle:
                found += re.findall(r"def (test_t099_\w*)", handle.read())
        self.assertTrue(found)

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("checkout-api"))
