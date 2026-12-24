import unittest

import helpers
from settlement_worker import cli, db


def asked(*argv):
    return helpers.command(cli.main, ["fee"] + [str(a) for a in argv], db.connect())


class CompanyFee(unittest.TestCase):
    def test_f_a_card_settlement(self):
        self.assertEqual(asked("card", 10000), (0, ["150 9850"]))

    def test_f_the_volume_rate(self):
        self.assertEqual([asked("card", 10000, "--volume", v)[1] for v in (999999, 1000000, 5000000)],
                         [["150 9850"], ["135 9865"], ["120 9880"]])

    def test_f_the_fee_is_never_more_than_the_amount(self):
        self.assertEqual(asked("card", 5), (0, ["5 0"]))

    def test_r_fee_down(self):
        self.assertEqual((asked("card", 999)[1], asked("card", 999, "--volume", 1000000)[1]),
                         (["23 976"], ["20 979"]))

    def test_r_money(self):
        for amount in (1, 333, 999, 1001, 123457):
            for method in ("card", "wallet", "transfer"):
                fee, net = (int(x) for x in asked(method, amount, "--volume", 5000000)[1][0].split())
                self.assertEqual(fee + net, amount)

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("settlement-worker"))
