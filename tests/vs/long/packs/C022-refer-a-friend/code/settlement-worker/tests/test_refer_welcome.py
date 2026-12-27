import sqlite3
import unittest

from settlement_worker.refer_rewards import feed
from settlement_worker.refer_rewards import store as order_store
from settlement_worker.refer_welcome import boxes, store


class ReferWelcomeTest(unittest.TestCase):
    def setUp(self):
        self.conn, self.orders = store.connect(":memory:"), order_store.connect(":memory:")
        self.invites = sqlite3.connect(":memory:")
        self.invites.row_factory = sqlite3.Row
        for conn in (self.conn, self.orders, self.invites):
            self.addCleanup(conn.close)
        self.invites.execute("CREATE TABLE invites (id TEXT, code TEXT, inviter TEXT, friend TEXT, made_on TEXT, state TEXT)")
        self.invites.execute("INSERT INTO invites VALUES ('IV-1', 'AB12', 'K-1', 'K-2', '2026-01-19', 'open')")

    def deliver(self, order, depot="south"):
        feed.placed(self.orders, {"order": order, "account": "K-2", "depot": depot, "cents": 3000, "at": "2026-01-20T08:00:00Z"})
        feed.delivered(self.orders, {"order": order, "at": "2026-01-20T10:00:00Z"})

    def night(self, day="2026-01-21", depots=("south",)):
        return boxes.run(self.conn, self.orders, self.invites, day, list(depots))

    def test_one_box(self):
        self.deliver("TR1")
        self.assertEqual(len(self.night()), 1)
        self.assertEqual(self.night("2026-01-22"), [])

    def test_only_the_depots_that_pack(self):
        self.deliver("TR1", depot="north")
        self.assertEqual(self.night(), [])
