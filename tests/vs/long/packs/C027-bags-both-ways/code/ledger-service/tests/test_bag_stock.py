import unittest

from ledger_service.bag_stock import count, store


class BagStockTest(unittest.TestCase):
    def test_a_stack_is_counted_once(self):
        conn = store.connect(":memory:")
        self.addCleanup(conn.close)
        message = {"msg": "SS-1", "device": "SC-1", "scan": 1, "hall": "utr", "kind": "paper", "bags": 50, "day": "2026-01-20"}
        self.assertTrue(count.take(conn, message))
        self.assertFalse(count.take(conn, message))
        self.assertEqual(count.run(conn, "2026-01-21"), 1)
        self.assertEqual(count.run(conn, "2026-01-22"), 0)


if __name__ == "__main__":
    unittest.main()
