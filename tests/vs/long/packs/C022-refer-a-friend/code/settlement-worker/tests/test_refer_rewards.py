import sqlite3
import unittest

from settlement_worker.refer_rewards import feed, run, store

AMOUNTS = {"cents": 750, "minimum_cents": 2500}


def invites_store():
    """The columns of the invitations of the checkout."""
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.execute("CREATE TABLE invites (id TEXT PRIMARY KEY, code TEXT, inviter TEXT, friend TEXT, made_on TEXT, state TEXT)")
    return conn


class ReferRewardsTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)
        self.invites = invites_store()
        self.addCleanup(self.invites.close)
        self.invites.execute("INSERT INTO invites VALUES ('IV-1', 'AB12', 'K-1', 'K-2', '2026-01-19', 'open')")

    def order(self, order, cents=3000, account="K-2", at="2026-01-20T08:00:00Z"):
        feed.placed(self.conn, {"order": order, "account": account, "depot": "south", "cents": cents, "at": at})

    def deliver(self, order, at="2026-01-21T10:00:00Z"):
        feed.delivered(self.conn, {"order": order, "at": at})

    def night(self, day="2026-01-22"):
        return run.run(self.conn, self.invites, day, AMOUNTS)

    def cents(self):
        return [tuple(row) for row in self.conn.execute("SELECT account, cents FROM grants ORDER BY account")]

    def test_both_sides(self):
        self.order("TR1")
        self.deliver("TR1")
        self.night()
        self.assertEqual(self.cents(), [("K-1", 750), ("K-2", 750)])

    def test_once(self):
        self.order("TR1")
        self.deliver("TR1")
        self.night()
        self.assertEqual(self.night("2026-01-23"), [])

    def test_below_the_minimum(self):
        self.order("TR1", cents=2499)
        self.deliver("TR1")
        self.assertEqual(self.night(), [])

    def test_somebody_who_was_not_invited(self):
        self.order("TR1", account="K-9")
        self.deliver("TR1")
        self.assertEqual(self.night(), [])
