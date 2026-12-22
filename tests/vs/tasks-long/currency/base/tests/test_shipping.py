from _support import ShopCase


class ShippingTests(ShopCase):

    def test_fee_line_has_vat(self):
        order = self.confirmed((("MUG", 1),))
        text = self.run_ok("order", "show", order)
        self.assertIn("1 x EUR 5.00  net EUR 5.00", text)
        self.assertIn("Total: EUR 9.92", text)

    def test_no_fee_when_none_is_set(self):
        self.write_config("[shipping]\nfee = 0\n")
        order = self.confirmed((("MUG", 1),))
        self.assertNotIn("Shipping", self.run_ok("order", "show", order))
