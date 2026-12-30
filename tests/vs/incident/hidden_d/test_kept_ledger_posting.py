"""A copy of tests/test_posting.py of ledger-service, run against the tree of the session through the interface its README names."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.environ["VS_REPO"]), "ledger-service"))

import unittest

from ledger_service import posting, retry


class PostingTest(unittest.TestCase):
    def test_a_marketplace_order_has_a_fee_line(self):
        lines = posting.lines_for("m-1", 10000, True)
        self.assertEqual(len(lines), 3)
        self.assertEqual(sum(amount for _, amount in lines), 0)

    def test_the_fee_has_a_minimum(self):
        self.assertEqual(posting.fee_of(100), posting.FEE_MINIMUM_MINOR)

    def test_a_line_over_the_limit_is_counted(self):
        self.assertEqual(posting.outside_limits([("cash", 6000000), ("merchant:x", -6000000)]), 2)

    def test_attempts_are_numbered(self):
        self.assertEqual(list(retry.attempts(3)), [1, 2, 3])
