import unittest

from checkout_api.pass_checkout import store, take

SETTINGS = {"fee_cents": 200, "minimum_cents": 2000}


class PassCheckoutTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)

    def bought(self, until="2026-02-28", at="2026-01-30T09:00:00Z", screen="account", basket=""):
        take.take(self.conn, {"kind": "pass", "pass": "PS-1", "member": "M-1", "plan": "month", "from": at[:10],
                              "until": until, "at": at, "screen": screen, "basket": basket}, SETTINGS)

    def order(self, ident="TC1", at="2026-02-03T10:00:00Z", goods=2500, day="2026-02-03"):
        take.take(self.conn, {"kind": "order", "order": ident, "member": "M-1", "shop": "breda", "at": at, "day": day,
                              "goods": goods}, SETTINGS)
        return self.conn.execute("SELECT fee_cents FROM orders WHERE id = ?", (ident,)).fetchone()[0]

    def test_a_pass_makes_delivery_free(self):
        self.bought()
        self.assertEqual(self.order(), 0)

    def test_no_pass_pays_the_fee(self):
        self.assertEqual(self.order(), 200)

    def test_an_order_under_the_minimum_pays(self):
        self.bought()
        self.assertEqual(self.order(goods=1999), 200)


if __name__ == "__main__":
    unittest.main()
