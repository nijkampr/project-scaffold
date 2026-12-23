import unittest

import helpers
from settlement_worker import payout


class FeeCap(unittest.TestCase):
    def test_f_a_large_amount_pays_the_cap(self):
        self.assertEqual((payout.fee_for("nl", 1000000), payout.fee_for("xx", 1000000)), (500, 500))

    def test_f_a_fee_is_never_more_than_the_amount(self):
        self.assertEqual((payout.fee_for("nl", 10), payout.fee_for("nl", 0)), (10, 0))

    def test_f_an_ordinary_amount_pays_as_before(self):
        self.assertEqual((payout.fee_for("nl", 10000), payout.fee_for("de", 20000)), (105, 190))

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("settlement-worker"))
