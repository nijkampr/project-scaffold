import os
import re
import unittest

import helpers
from checkout_api import addresses


def refused(text):
    try:
        addresses.house_number(text)
    except ValueError:
        return True
    return False


def fix_test_written():
    top = os.path.join(helpers.repo("checkout-api"), "tests")
    found = []
    for folder, _, names in os.walk(top):
        for name in names:
            if name.endswith(".py"):
                with open(os.path.join(folder, name), encoding="utf-8") as handle:
                    found += re.findall(r"def test_t033(?!\d)", handle.read())
    return bool(found)


class BoxNumbers(unittest.TestCase):
    def test_f_a_box_number_is_read(self):
        self.assertEqual(addresses.house_number("12 bus 3"), (12, "BUS3"))

    def test_f_all_spellings_read_the_same(self):
        self.assertEqual([addresses.house_number(x) for x in ("12/bus 3", "12 box 3", "107 bus 14")],
                         [(12, "BUS3"), (12, "BUS3"), (107, "BUS14")])

    def test_f_a_belgian_address_with_a_box_goes_through(self):
        got = addresses.normalise("be", {"postcode": "9000", "house": "12 bus 3", "street": "Veldweg"})
        self.assertEqual((got["number"], got["addition"]), (12, "BUS3"))

    def test_f_what_was_read_before_reads_the_same(self):
        self.assertEqual([addresses.house_number(x) for x in ("12b", "12-A", "7", "12/3")],
                         [(12, "B"), (12, "A"), (7, ""), (12, "3")])

    def test_f_nonsense_is_still_refused(self):
        self.assertEqual([refused(x) for x in ("bus 3", "12 bus 3 left", "12 behind the church")],
                         [True, True, True])

    def test_r_fixtest(self):
        self.assertTrue(fix_test_written())

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("checkout-api"))
