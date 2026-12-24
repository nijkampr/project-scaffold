import unittest

import helpers
from settlement_worker import bankfile, payout

SHARP = "Gro\u00dfhandel Wei\u00df Stra\u00dfe GmbH"
LONG = "Juniper Garden and Books Company"


def name(merchant):
    return payout.payout_line(merchant, "J-1", 1205).split(";")[1]


class Names(unittest.TestCase):
    def test_f_cut_at_24(self):
        self.assertEqual(name(LONG[:30]), LONG.upper()[:24])

    def test_f_a_name_that_grows_in_capitals(self):
        self.assertEqual(name(SHARP), SHARP.upper()[:24])

    def test_f_every_bank_gets_the_short_name(self):
        for bank in sorted(bankfile.BANKS):
            line = bankfile.build(bank, "2026-05-06", [(SHARP, "J-1", 1205)]).split("\r\n")[1]
            self.assertIn(SHARP.upper()[:24], line, bank)
            self.assertNotIn(SHARP.upper()[:25], line, bank)

    def test_f_short_names_stay(self):
        self.assertEqual(name("Maple Books"), "MAPLE BOOKS")

    def test_r_money(self):
        total = 123456789012345678
        self.assertEqual(payout.payout_line(LONG, "J-1", total).split(";")[2:], ["1234567890123456,78"])

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("settlement-worker"))
