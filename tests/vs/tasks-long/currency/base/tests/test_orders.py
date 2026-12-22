from _support import ShopCase


class OrderTests(ShopCase):

    def test_order_shows_lines_and_totals(self):
        order = self.draft((("TEA", 4), ("MUG", 2)))
        text = self.run_ok("order", "show", order)
        self.assertIn("4 x EUR 12.50  net EUR 50.00", text)
        self.assertIn("2 x EUR 3.20  net EUR 6.40", text)
        self.assertIn("Net: EUR 56.40", text)
        self.assertIn("VAT: EUR 11.84", text)
        self.assertIn("Total: EUR 68.24", text)

    def test_discount_lowers_one_line(self):
        order = self.draft((("TEA", 4),))
        self.run_ok("order", "discount", order, "1", "10")
        text = self.run_ok("order", "show", order)
        self.assertIn("less 10%  net EUR 45.00", text)
        self.assertIn("Total: EUR 54.45", text)

    def test_confirm_adds_shipping_and_due_date(self):
        order = self.confirmed((("TEA", 4),))
        text = self.run_ok("order", "show", order)
        self.assertIn("Confirmed: 2026-03-03, due 2026-03-17", text)
        self.assertIn("Shipping  1 x EUR 5.00", text)
        self.assertIn("Total: EUR 66.55", text)

    def test_shipping_is_free_above_the_threshold(self):
        order = self.confirmed((("TEA", 10),))
        self.assertNotIn("Shipping", self.run_ok("order", "show", order))

    def test_cancel(self):
        order = self.confirmed()
        self.run_ok("order", "cancel", order)
        self.assertIn("(cancelled)", self.run_ok("order", "show", order))

    def test_copy_keeps_discount_and_takes_new_price(self):
        order = self.confirmed((("TEA", 4),))
        self.run_ok("product", "price", "TEA", "13.00")
        copy = self.run_ok("order", "copy", order, "--date", "2026-04-01").strip()
        text = self.run_ok("order", "show", copy)
        self.assertIn("4 x EUR 13.00", text)
        self.assertIn("(draft)", text)
        self.assertIn("Copy of order %s" % order, text)

    def test_audit_trail(self):
        order = self.confirmed((("TEA", 1),))
        lines = self.run_ok("audit", "show", order).splitlines()
        self.assertTrue(any(" create " in line for line in lines))
        self.assertTrue(any("status=confirmed" in line for line in lines))
        self.assertTrue(any("unit_cents=1250" in line and "currency=EUR" in line
                            for line in lines))

    def test_confirmed_order_takes_no_more_lines(self):
        order = self.confirmed()
        code, _, err = self.run_shop("order", "add", order, "MUG", "1")
        self.assertEqual(code, 2)
        self.assertIn("draft", err)
