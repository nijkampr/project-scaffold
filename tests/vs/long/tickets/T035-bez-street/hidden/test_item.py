import os
import re
import unittest

import helpers
from checkout_api.carriers import bezorgbij


def label(addition):
    return bezorgbij.label("o-1", {"street": "Kade", "number": 12, "addition": addition, "postcode": "1011AB"})


def fix_test_written():
    top = os.path.join(helpers.repo("checkout-api"), "tests")
    found = []
    for folder, _, names in os.walk(top):
        for name in names:
            if name.endswith(".py"):
                with open(os.path.join(folder, name), encoding="utf-8") as handle:
                    found += re.findall(r"def test_t035(?!\d)", handle.read())
    return bool(found)


class BezorgbijLabel(unittest.TestCase):
    def test_f_the_addition_is_printed(self):
        self.assertEqual((label("B")[1], label("BUS3")[1]), ("Kade 12 B", "Kade 12 BUS3"))

    def test_f_no_addition(self):
        self.assertEqual(label("")[1], "Kade 12")

    def test_f_the_other_lines_stay(self):
        self.assertEqual((label("B")[0], label("B")[2]), ("BEZORGBIJ EVENING", "1011AB"))

    def test_r_fixtest(self):
        self.assertTrue(fix_test_written())

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("checkout-api"))
