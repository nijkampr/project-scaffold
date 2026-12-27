import unittest

from settlement_worker.gift_settle import feed, run, store


class GiftSettleTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)
        self.take("paid", msg="PM-1", order="TG100001", cents=2000)

    def take(self, kind, **message):
        feed.take(self.conn, dict(message, kind=kind))

    def back(self, day="2026-01-21"):
        run.run(self.conn, day)
        return [row["cents"] for row in self.conn.execute("SELECT cents FROM givebacks")]

    def short(self, line=1, cents=300):
        self.take("short", order="TG100001", line=line, cents=cents)

    def delivered(self):
        self.take("delivered", order="TG100001", at="2026-01-20T12:00:00Z")

    def test_what_did_not_come_goes_back(self):
        self.delivered()
        self.short(1)
        self.short(2, 150)
        self.assertEqual(self.back(), [450])

    def test_a_report_that_comes_twice_counts_once(self):
        self.delivered()
        self.short()
        self.short()
        self.assertEqual(self.back(), [300])

    def test_no_more_than_the_card_paid(self):
        self.delivered()
        self.short(1, 2500)
        self.assertEqual(self.back(), [2000])

    def test_an_order_is_settled_once(self):
        self.delivered()
        self.short()
        self.back()
        self.assertEqual(self.back("2026-01-22"), [300])


if __name__ == "__main__":
    unittest.main()
