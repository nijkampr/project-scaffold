import unittest

from settlement_worker.plan_refunds import run, send, store


class Refunds(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)

    def end(self, member="MB-1", cents=600, ended="2026-01-21", days=30):
        self.conn.execute("INSERT INTO ends VALUES (?, ?, ?, '2026-01-01', ?, ?)", (member, "PG-" + member, cents, days, ended))

    def test_the_days_that_are_left(self):
        self.end()
        self.assertEqual([r["cents"] for r in run.run(self.conn, "2026-01-22")], [200])

    def test_once(self):
        self.end()
        run.run(self.conn, "2026-01-22")
        self.assertEqual(run.run(self.conn, "2026-01-23"), [])

    def test_nothing_after_the_period(self):
        self.end(ended="2026-03-01")
        self.assertEqual(run.run(self.conn, "2026-03-02"), [])

    def test_a_refund_is_sent_once(self):
        self.end()
        run.run(self.conn, "2026-01-22")
        self.assertEqual(send.send(self.conn, "2026-01-23"), (1, 200))
        self.assertEqual(send.send(self.conn, "2026-01-27"), (0, 0))
