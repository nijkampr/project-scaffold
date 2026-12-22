from _support import ShopCase


class PaymentTests(ShopCase):

    def test_paying_in_parts(self):
        order = self.confirmed((("TEA", 4),))
        self.assertEqual(self.run_ok("pay", order, "20.00", "--date", "2026-03-04").strip(),
                         "open EUR 46.55")
        self.assertEqual(self.run_ok("pay", order, "46.55", "--date", "2026-03-05").strip(),
                         "open EUR 0.00")
        self.assertEqual(self.run_ok("report", "overdue").strip(), "Nothing open.")

    def test_overdue_after_the_due_date(self):
        order = self.confirmed((("TEA", 4),))
        text = self.run_ok("report", "overdue", "--date", "2026-03-20")
        self.assertIn("order %s" % order, text)
        self.assertIn("open EUR 66.55", text)
        self.assertIn("3 days late", text)
