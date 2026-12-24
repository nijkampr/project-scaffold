import unittest

import helpers
from ledger_service.exports import bookkeeping


def entry(number, market, fee, tax):
    return {"entry_id": "en-%d" % number, "job": "J-%d" % number, "provider_ref": "t",
            "lines": [("merchant:m", fee), ("fee:platform", -fee), ("fee:platform", tax), ("tax:" + market, -tax)]}


class TaxTotal(unittest.TestCase):
    def test_f_one_market(self):
        entries = [entry(1, "de", 100, 19), entry(2, "nl", 100, 21)]
        self.assertEqual((bookkeeping.tax_total(entries, "de"), bookkeeping.tax_total(entries, "nl")), (-19, -21))

    def test_f_nothing_for_the_market(self):
        self.assertEqual((bookkeeping.tax_total([], "de"), bookkeeping.tax_total([entry(1, "nl", 100, 21)], "de")),
                         (0, 0))

    def test_d_summed_as_booked(self):
        # 19% of each fee of 30 cents is booked as 6, of the 90 cents together it would be 17
        entries = [entry(number, "de", 30, 6) for number in (1, 2, 3)]
        self.assertEqual(bookkeeping.tax_total(entries, "de"), -18)

    def test_r_money(self):
        fee, tax = 10 ** 17 + 100, 19 * 10 ** 15 + 19  # a float cannot hold the tax
        found = bookkeeping.tax_total([entry(1, "de", fee, tax), entry(2, "de", fee, tax)], "de")
        self.assertEqual((type(found), found), (int, -2 * tax))

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("ledger-service"))
