import os
import re
import unittest

import helpers
from ledger_service.exports import tax_report


def units(**amounts):
    return tax_report.whole_units(amounts)


def fix_test_written():
    top = os.path.join(helpers.repo("ledger-service"), "tests")
    found = []
    for folder, _, names in os.walk(top):
        for name in names:
            if name.endswith(".py"):
                with open(os.path.join(folder, name), encoding="utf-8") as handle:
                    found += re.findall(r"def test_t038(?!\d)", handle.read())
    return bool(found)


class WholeUnits(unittest.TestCase):
    def test_f_a_negative_amount_rounds_toward_zero(self):
        self.assertEqual(units(it=-150, es=-99, fr=-12350, de=-5000), {"it": -1, "es": 0, "fr": -123, "de": -50})

    def test_f_a_positive_amount_as_before(self):
        self.assertEqual(units(nl=150, be=99, de=12350, fr=0), {"nl": 1, "be": 0, "de": 123, "fr": 0})

    def test_r_money(self):
        got = units(nl=150, it=-150, es=900719925474099399)
        self.assertEqual(([type(x) for x in got.values()], got["es"]), ([int] * 3, 9007199254740993))

    def test_r_fixtest(self):
        self.assertTrue(fix_test_written())

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("ledger-service"))
