"""A copy of tests/test_retry.py of settlement-worker, run against the tree of the session through the interface its README names."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.environ["VS_REPO"]), "settlement-worker"))

import unittest

from settlement_worker import config, retry


class RetryTest(unittest.TestCase):
    def test_delay_doubles(self):
        settings = config.load()
        self.assertEqual([retry.delay(n, settings) for n in (1, 2, 3)], [2, 4, 8])

    def test_stops_at_the_limit(self):
        self.assertFalse(retry.should_retry(5, config.load()))
