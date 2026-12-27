import unittest

from checkout_api.stamp_pay import apply, store


class StampPayTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)

    def card(self, ident, account="AC-1", full_on="2026-01-18", state="ready"):
        self.conn.execute("INSERT INTO full_cards VALUES (?, ?, ?, ?)", (ident, account, full_on, state))

    def want(self, number, total=4000, account="AC-1"):
        self.conn.execute("INSERT INTO wants VALUES (?, ?, 'TZ1', ?, '2026-01-20')", ("SW-%d" % number, account, total))

    def test_a_card_goes_on_an_order_once(self):
        self.card("SC-1")
        self.want(1)
        self.want(2)
        self.assertEqual(apply.run(self.conn, "2026-01-21", 550), ["SP-1"])
        self.assertEqual(apply.run(self.conn, "2026-01-22", 550), [])

    def test_no_card_no_payout(self):
        self.want(1)
        self.assertEqual(apply.run(self.conn, "2026-01-21", 550), [])


if __name__ == "__main__":
    unittest.main()
