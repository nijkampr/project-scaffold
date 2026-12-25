import unittest

from checkout_api.bill_orders import price, store


class BillOrders(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.agree("AG-1", 300, "2026-01-01", "2025-12-20")

    def agree(self, ident, cents, from_day, entered):
        self.conn.execute("INSERT INTO agreements VALUES (?, 'BA-1', 'coffee', ?, ?, ?)", (ident, cents, from_day, entered))

    def line(self, ident="BL-1", day="2026-01-20", state="ordered"):
        self.conn.execute("INSERT INTO lines VALUES (?, 'TB1', 'BA-1', 'coffee', 2, 'goods', ?, ?, NULL)", (ident, day, state))

    def cents(self):
        return [row["cents_each"] for row in self.conn.execute("SELECT cents_each FROM lines ORDER BY id")]

    def test_the_price_agreed_for_the_account(self):
        self.line()
        self.assertEqual(price.run(self.conn, "2026-01-20"), ["BL-1"])
        self.assertEqual(self.cents(), [300])

    def test_an_agreement_holds_until_the_next_one(self):
        self.agree("AG-2", 350, "2026-01-21", "2026-01-21")
        self.line()
        self.line("BL-2", "2026-01-21")
        price.run(self.conn, "2026-01-20")
        price.run(self.conn, "2026-01-21")
        self.assertEqual(self.cents(), [300, 350])

    def test_a_cancelled_line_has_no_price(self):
        self.line(state="cancelled")
        self.assertEqual(price.run(self.conn, "2026-01-20"), [])


if __name__ == "__main__":
    unittest.main()
