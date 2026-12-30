"""A copy of tests/test_quote.py of checkout-api, run against the tree of the session through the interface its README names."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.environ["VS_REPO"]), "checkout-api"))

import unittest

from checkout_api import quote


class QuoteTest(unittest.TestCase):
    def test_a_normal_order_pays_the_surcharge_of_its_method(self):
        self.assertEqual(quote.quote("nl", "card", 1000), {"problems": [], "surcharge_minor": 25})

    def test_too_small_and_too_large_are_refused(self):
        self.assertEqual(quote.quote("de", "card", 99)["problems"], ["too small"])
        self.assertEqual(quote.quote("de", "card", 700001)["problems"], ["too large"])
