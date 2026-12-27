import unittest

from settlement_worker.refer_returns import back, feed, store
from settlement_worker.refer_rewards import store as grant_store


class ReferReturnsTest(unittest.TestCase):
    def setUp(self):
        self.conn, self.grants = store.connect(":memory:"), grant_store.connect(":memory:")
        self.addCleanup(self.conn.close)
        self.addCleanup(self.grants.close)
        self.grants.execute("INSERT INTO grants VALUES ('GR-1', 'IV-1', 'K-1', 'inviter', 750, 'TR1', '2026-01-20', 'active')")

    def refund(self, order="TR1", kind="order", cents=3000):
        feed.take(self.conn, {"refund": "RD-1", "order": order, "kind": kind, "reason": "refused", "cents": cents,
                              "day": "2026-01-20"})

    def test_a_refunded_order(self):
        self.refund()
        self.assertEqual(back.run(self.conn, self.grants, "2026-01-21"), ["GR-1"])
        self.assertEqual(back.run(self.conn, self.grants, "2026-01-22"), [])

    def test_another_order(self):
        self.refund(order="TR2")
        self.assertEqual(back.run(self.conn, self.grants, "2026-01-21"), [])
