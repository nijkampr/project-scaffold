import unittest

from checkout_api.label_till import ring, store


class CheckoutLaneTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)

    def change(self, ident, cents, starts, sku="SK-1", per="piece", state="ok"):
        self.conn.execute("INSERT INTO changes (id, sku, name, per, cents, starts, entered, state) VALUES (?, ?, 'oat milk', ?, ?, "
                          "?, '2026-01-10T10:00:00Z', ?)", (ident, sku, per, cents, starts, state))

    def rung(self, at, qty=2, sku="SK-1", sale="SA-1"):
        ring.sale(self.conn, {"sale": sale, "shop": "leiden", "at": at, "payer": "PY-1", "items": [{"sku": sku, "qty": qty}]})
        return [row["cents"] for row in self.conn.execute("SELECT cents FROM lines WHERE sale = ?", (sale,))]

    def test_the_change_that_started_last(self):
        self.change("PH-1", 189, "2026-01-12T00:00:00Z")
        self.change("PH-2", 199, "2026-01-19T00:00:00Z")
        self.change("PH-3", 209, "2026-01-26T00:00:00Z")
        self.assertEqual(self.rung("2026-01-20T10:00:00Z"), [398])

    def test_a_withdrawn_change_is_nothing(self):
        self.change("PH-1", 189, "2026-01-12T00:00:00Z")
        self.change("PH-2", 999, "2026-01-19T00:00:00Z", state="withdrawn")
        self.assertEqual(self.rung("2026-01-20T10:00:00Z"), [378])

    def test_a_weight(self):
        self.change("PH-1", 399, "2026-01-12T00:00:00Z", per="kg")
        self.assertEqual(self.rung("2026-01-20T10:00:00Z", qty=250), [100])

    def test_a_sale_that_comes_again(self):
        self.change("PH-1", 189, "2026-01-12T00:00:00Z")
        self.rung("2026-01-20T10:00:00Z")
        self.assertEqual(self.rung("2026-01-20T10:00:00Z"), [378])


if __name__ == "__main__":
    unittest.main()
