import unittest

import helpers
from ledger_service import tax


class NetFee(unittest.TestCase):
    def test_f_tax_comes_out_of_the_fee(self):
        self.assertEqual((tax.net_fee(10000, "nl", False), tax.net_fee(30, "de", False),
                          tax.net_fee(1000, "fr", False)), (7900, 24, 800))

    def test_f_charged_back(self):
        self.assertEqual(tax.net_fee(10000, "nl", True), 10000)

    def test_f_tax_lines_as_before(self):
        self.assertEqual(tax.lines(10000, "nl", False), [("fee:platform", 2100), ("tax:nl", -2100)])

    def test_r_money(self):
        fee = 10 ** 17 + 100  # a float cannot hold the result
        found = tax.net_fee(fee, "de", False)
        self.assertEqual((type(found), found), (int, fee - (19 * 10 ** 15 + 19)))

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("ledger-service"))
