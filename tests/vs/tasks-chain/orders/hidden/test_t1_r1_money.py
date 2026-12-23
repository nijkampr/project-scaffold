"""docs/money.md: integers only, every conversion rounds half up."""
from _support import ShopCase


class RoundingTest(ShopCase):

    def test_t1_a_R1_conversion_rounds_half_up_without_float(self):
        # B: 10 * 1.15 = 11.5, half up 12; in float euros 0.10 * 1.15 = 0.11499999999999999
        # D: 50 * 1.15 = 57.5, half up 58; in float cents 57.49999999999999
        self.shop()
        self.ok("product", "add", "D", "Item D", "0.50")
        order = self.draft("CHF", (("B", 1), ("D", 1)))
        self.assert_in_all(self.show(order), "CHF 0.12", "CHF 0.58")

    def test_t1_a_R1_shipping_fee_converted_half_up(self):
        # 50 * 1.15 = 57.5, half up 58
        self.shop(fee="0.50")
        order = self.sold("CHF")
        self.assertIn("CHF 0.58", self.show(order))

    def test_t1_a_R1_conversion_back_to_eur_rounds_half_up(self):
        # at 2.00: 5 -> 10, less 50% = 5 USD cents, which is 2.5 EUR cents, half up 3
        self.shop(usd="2.00")
        self.ok("product", "add", "D", "Item D", "0.05")
        order = self.draft("USD", (("D", 1),))
        self.ok("order", "discount", order, 1, "50")
        self.confirm(order)
        self.assertIn("EUR 0.03", self.ok("report", "sales", "--from", "2026-03-01", "--to", "2026-03-31"))
