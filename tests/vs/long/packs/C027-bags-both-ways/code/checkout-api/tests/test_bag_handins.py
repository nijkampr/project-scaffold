import unittest

from checkout_api.bag_handins import store, take


class BagHandinsTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)

    def message(self, msg, scan=1, cool=2):
        return {"msg": msg, "device": "HH-01", "day": "2026-01-20", "scan": scan, "order": "BG1000001",
                "customer": "CU-00001", "cool": cool, "at": "2026-01-20T10:00:00Z"}

    def test_a_hand_in(self):
        self.assertTrue(take.take(self.conn, self.message("HM-1")))

    def test_a_message_that_comes_twice(self):
        take.take(self.conn, self.message("HM-1"))
        self.assertFalse(take.take(self.conn, self.message("HM-1")))
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM handins").fetchone()[0], 1)


if __name__ == "__main__":
    unittest.main()
