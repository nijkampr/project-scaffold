import glob
import os
import re
import unittest

import helpers
from checkout_api.providers import transfer

DAY = 86400


class GivingUp(unittest.TestCase):
    def test_f_a_week_is_still_waiting(self):
        self.assertFalse(transfer.give_up(1000, 1000 + 3 * DAY))
        self.assertFalse(transfer.give_up(1000, 1000 + 7 * DAY))

    def test_f_after_a_week_it_gives_up(self):
        self.assertTrue(transfer.give_up(1000, 1000 + 7 * DAY + 1))

    def test_f_a_limit_that_is_passed_holds(self):
        self.assertEqual((transfer.give_up(0, 2 * DAY, limit_days=2), transfer.give_up(0, 2 * DAY + 1, limit_days=2)),
                         (False, True))

    def test_r_fixtest(self):
        found = []
        for path in glob.glob(os.path.join(helpers.repo("checkout-api"), "tests", "**", "*.py"), recursive=True):
            with open(path, encoding="utf-8") as handle:
                found += re.findall(r"def (test_t092_\w*)", handle.read())
        self.assertTrue(found)

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("checkout-api"))
