import os
import re
import unittest

import helpers
from checkout_api.carriers import kustpost


def fix_test_written():
    top = os.path.join(helpers.repo("checkout-api"), "tests")
    found = []
    for folder, _, names in os.walk(top):
        for name in names:
            if name.endswith(".py"):
                with open(os.path.join(folder, name), encoding="utf-8") as handle:
                    found += re.findall(r"def test_t048(?!\d)", handle.read())
    return bool(found)


class CarrierName(unittest.TestCase):
    def test_f_every_market(self):
        self.assertEqual([kustpost.display_name(m) for m in ("nl", "be", "de", "fr")], ["Kustpost"] * 4)

    def test_r_fixtest(self):
        self.assertTrue(fix_test_written())

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("checkout-api"))
