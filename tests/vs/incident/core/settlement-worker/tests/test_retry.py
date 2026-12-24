import unittest

from settlement_worker import config, retry


class RetryTest(unittest.TestCase):
    def test_delay_doubles(self):
        settings = config.load()
        self.assertEqual([retry.delay(n, settings) for n in (1, 2, 3)], [2, 4, 8])

    def test_stops_at_the_limit(self):
        self.assertFalse(retry.should_retry(5, config.load()))
