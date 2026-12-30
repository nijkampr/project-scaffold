"""A copy of tests/test_payout.py of settlement-worker, run against the tree of the session through the interface its README names."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.environ["VS_REPO"]), "settlement-worker"))

import unittest

from settlement_worker import payout
from settlement_worker.events import outbound


class PayoutTest(unittest.TestCase):
    def test_fee_of_a_known_market(self):
        self.assertEqual(payout.fee_for("nl", 10000), 105)

    def test_line_has_a_decimal_comma(self):
        self.assertTrue(payout.payout_line("shop", "J-ab", 1205).endswith(";12,05"))

    def test_each_outgoing_event_names_its_job(self):
        self.assertEqual(outbound.settlement_completed("J-1", "now")["job"], "J-1")
        self.assertEqual(outbound.refund_completed("J-1", "now")["type"], "refund.completed")
