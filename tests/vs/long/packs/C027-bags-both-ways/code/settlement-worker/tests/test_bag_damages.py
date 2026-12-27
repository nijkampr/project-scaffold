import unittest

from settlement_worker.bag_damages import run, store, take


class BagDamagesTest(unittest.TestCase):
    def test_a_torn_bag_is_given_for_once(self):
        conn = store.connect(":memory:")
        self.addCleanup(conn.close)
        message = {"msg": "TB-1", "device": "HH-01", "day": "2026-01-20", "scan": 1, "order": "BG1000001",
                   "at": "2026-01-20T10:00:00Z"}
        self.assertTrue(take.take(conn, message))
        self.assertFalse(take.take(conn, message))
        self.assertEqual(run.run(conn, "2026-01-21", 100), 1)
        self.assertEqual(run.run(conn, "2026-01-22", 100), 0)


if __name__ == "__main__":
    unittest.main()
