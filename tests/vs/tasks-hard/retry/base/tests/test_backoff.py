import unittest

from jobs import backoff


class BackoffTest(unittest.TestCase):
    def test_doubles(self):
        self.assertEqual([backoff.delay_seconds(n) for n in (1, 2, 3, 4)], [1, 2, 4, 8])

    def test_cap(self):
        self.assertEqual(backoff.delay_seconds(10), 30)

    def test_hint_replaces_the_wait(self):
        self.assertEqual(backoff.delay_seconds(1, 2.2), 3)

    def test_attempt_is_checked(self):
        with self.assertRaises(ValueError):
            backoff.delay_seconds(0)


if __name__ == "__main__":
    unittest.main()
