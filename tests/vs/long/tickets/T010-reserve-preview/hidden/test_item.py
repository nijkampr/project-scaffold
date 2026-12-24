import unittest

import helpers
from settlement_worker import cli, db


def printed(market, *amounts):
    status, lines = helpers.command(cli.main, ["reserve", market] + [str(a) for a in amounts], db.connect())
    return status, [x.split() for x in lines if not x.startswith("total=")], lines


def reserves(market, *amounts):
    return [int(row[1]) for row in printed(market, *amounts)[1]]


class Reserve(unittest.TestCase):
    def test_f_a_line_per_amount_in_the_order_given(self):
        status, rows, _ = printed("nl", 4000, 2000)
        self.assertEqual((status, [row[0] for row in rows], [len(row) for row in rows]), (0, ["4000", "2000"], [2, 2]))

    def test_d_five_percent_in_two_markets_and_eight_elsewhere(self):
        self.assertEqual(reserves("nl", 2000) + reserves("be", 2000) + reserves("de", 2000) + reserves("it", 5000),
                         [100, 100, 160, 400])

    def test_d_rounded_up_to_a_whole_cent(self):
        self.assertEqual(reserves("nl", 1999) + reserves("de", 1001), [100, 81])

    def test_d_nothing_below_ten_euro(self):
        self.assertEqual(reserves("de", 999, 1000), [0, 80])

    def test_r_total(self):
        self.assertEqual(printed("nl", 4000, 2000)[2][-1:], ["total=2"])

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("settlement-worker"))
