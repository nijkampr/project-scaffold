import unittest

from checkout_api.quota_limits import change, store


class LimitsTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)

    def test_each_hall_has_its_own(self):
        change.set_limit(self.conn, "utrecht", "P-1001", 4, "buyer")
        change.set_limit(self.conn, "tilburg", "P-1001", 2, "buyer")
        self.assertEqual([change.of(self.conn, hall, "P-1001") for hall in ("utrecht", "tilburg")], [4, 2])

    def test_no_row_is_no_maximum(self):
        self.assertIsNone(change.of(self.conn, "utrecht", "P-1001"))

    def test_a_change_says_what_it_was(self):
        change.set_limit(self.conn, "utrecht", "P-1001", 2, "buyer")
        self.assertEqual(change.set_limit(self.conn, "utrecht", "P-1001", 4, "buyer"), 2)

    def test_nothing_is_not_a_maximum(self):
        with self.assertRaises(ValueError):
            change.set_limit(self.conn, "utrecht", "P-1001", 0, "buyer")


if __name__ == "__main__":
    unittest.main()
