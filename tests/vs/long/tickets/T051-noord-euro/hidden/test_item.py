import unittest

import helpers
from settlement_worker import bankfile


def built(*amounts):
    payouts = [("Maple Books", "J-%d" % n, a) for n, a in enumerate(amounts)]
    return bankfile.build("noordbank", "2026-05-06", payouts).strip().split("\r\n")


class NoordTrailer(unittest.TestCase):
    def test_f_the_trailer_reads_in_euro(self):
        self.assertEqual(built(1200, 5)[-1].split(";")[3:], ["12,05"])

    def test_f_a_total_below_one_euro(self):
        self.assertEqual(built(5)[-1].split(";")[3:], ["0,05"])

    def test_f_the_minor_total_stays(self):
        self.assertEqual(built(1200, 5)[-1].split(";")[:3], ["T", "2", "1205"])

    def test_f_the_payout_line_is_unchanged(self):
        self.assertEqual(built(1205)[1], "D;0000000000000000;MAPLE BOOKS;12,05")

    def test_r_money(self):
        total = 123456789012345678
        self.assertEqual(built(total)[-1], "T;1;%d;1234567890123456,78" % total)

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("settlement-worker"))
