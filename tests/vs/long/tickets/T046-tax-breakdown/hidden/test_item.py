import unittest

import helpers
from ledger_service import tax


def parts(fee, market, charged_back=False):
    return tuple(tax.breakdown(fee, market, charged_back))


class Breakdown(unittest.TestCase):
    def test_f_nl(self):
        self.assertEqual((parts(100, "nl"), parts(250, "nl"), parts(100, "de")),
                         ((100, 21, 121), (250, 53, 303), (100, 19, 119)))

    def test_f_charged_back(self):
        self.assertEqual(parts(100, "nl", True), (100, 0, 100))

    def test_r_money(self):
        got = parts(900719925474099300, "nl")
        self.assertEqual(([type(x) for x in got], got[1], got[2] - got[0] - got[1]),
                         ([int] * 3, 189151184349560853, 0))

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("ledger-service"))
