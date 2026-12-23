from helpers import ShopCase


class RentalTest(ShopCase):
    def test_price_and_due_day(self):
        rental = self.rent()
        text = self.ok("rental", "show", rental)
        self.assertIn("due 2026-05-06", text)
        self.assertIn("EUR 36.00", text)

    def test_a_week_is_the_week_rate(self):
        self.assertIn("EUR 48.00", self.ok("rental", "show", self.rent(days=7)))

    def test_late_fee_skips_closed_days(self):
        self.ok("closed", "add", "2026-05-07", "holiday")
        text = self.ok("rental", "return", self.rent(), "--date", "2026-05-08")
        self.assertIn("late fee: EUR 18.00", text)

    def test_a_tool_goes_out_once(self):
        self.rent()
        code, _, err = self.run_shop("rental", "out", self.customer, "D1", "--date", "2026-05-04", "--days", "1")
        self.assertEqual(code, 1)
        self.assertIn("is out", err)

    def test_payment(self):
        rental = self.rent()
        self.assertIn("EUR 26.00", self.ok("pay", rental, "10.00", "--date", "2026-05-04"))
        self.assertEqual(self.run_shop("pay", rental, "99.00", "--date", "2026-05-04")[0], 1)
