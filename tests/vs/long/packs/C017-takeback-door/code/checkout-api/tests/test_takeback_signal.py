import unittest

from checkout_api.takeback_signal import count, store

class SignalTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)

    def test_a_file_that_comes_twice(self):
        message = {"msg": "DM-1", "handheld": "H-01", "day": "2026-01-27"}
        self.assertEqual([count.take(self.conn, message), count.take(self.conn, message)], [True, False])
        self.assertEqual(self.conn.execute("SELECT sendings FROM counts").fetchone()[0], 1)


if __name__ == "__main__":
    unittest.main()
