import unittest

from settlement_worker.loyal_returns import run, store, take


class LoyalReturnsTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)

    def say(self, **message):
        take.take(self.conn, dict({"at": "2026-01-20T10:00:00Z"}, **message))

    def back(self, ident="RT-1", order="TY1", account="LA-1", cents=1000, how="hall"):
        self.say(kind="return", id=ident, order=order, account=account, cents=cents, how=how)

    def states(self):
        return [r["state"] for r in self.conn.execute("SELECT state FROM returns ORDER BY id")]

    def test_the_share_of_the_points(self):
        self.say(kind="given", order="TY1", account="LA-1", points=60, cents=3000)
        self.back()
        run.run(self.conn, "2026-01-21")
        self.assertEqual([r["points"] for r in self.conn.execute("SELECT points FROM takes")], [20])
        self.assertEqual(self.states(), ["done"])
        self.assertEqual(run.run(self.conn, "2026-01-22"), [])

    def test_a_withdrawn_return_takes_nothing(self):
        self.say(kind="given", order="TY1", account="LA-1", points=60, cents=3000)
        self.back()
        self.say(kind="withdraw", id="RT-1")
        self.assertEqual(run.run(self.conn, "2026-01-21"), [])

    def test_a_return_that_comes_twice(self):
        self.say(kind="given", order="TY1", account="LA-1", points=60, cents=3000)
        self.back()
        self.back()
        self.assertEqual(len(run.run(self.conn, "2026-01-21")), 1)


if __name__ == "__main__":
    unittest.main()
