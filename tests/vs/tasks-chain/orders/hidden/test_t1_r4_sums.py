"""docs/reporting.md: a figure that adds up more than one order is in EUR.

Every conversion here is exact (see _support), so how it is split over lines does not matter.
"""
from _support import ShopCase

PERIOD = ("--from", "2026-03-01", "--to", "2026-03-31")


class SumTest(ShopCase):

    def test_t1_a_R4_sales_report_in_eur(self):
        self.sold("USD")
        self.sold()
        # 20.00 + 20.00; added as they are 22.00 + 20.00 = 42.00
        self.assertIn("EUR 40.00", self.ok("report", "sales", *PERIOD))

    def test_t1_a_R4_vat_report_in_eur(self):
        self.sold("USD")
        self.sold()
        self.assert_in_all(self.ok("report", "vat", *PERIOD), "EUR 40.00", "EUR 8.40")

    def test_t1_a_R4_top_customers_ranked_by_eur(self):
        self.shop()
        euro = self.new_customer("Euro Buyer")
        pound = self.new_customer("Pound Buyer")
        self.sold(None, (("C", 10),), euro)  # EUR 242.00
        self.sold("GBP", (("C", 11),), pound)  # GBP 226.27, which is EUR 266.20
        text = self.ok("report", "top-customers")
        self.assertIn("EUR 266.20", text)
        self.assertLess(text.index("Pound Buyer"), text.index("Euro Buyer"))

    def test_t1_a_R4_aging_report_in_eur(self):
        self.sold("USD")
        self.sold()
        # 24.20 + 24.20; added as they are 26.62 + 24.20 = 50.82
        self.assertIn("EUR 48.40", self.ok("report", "aging", "--date", "2026-03-10"))

    def test_t1_a_R4_statement_totals_in_eur(self):
        order = self.sold("USD")
        self.sold()
        self.ok("pay", order, "11.00", "--date", "2026-03-04")
        # invoiced 24.20 + 24.20, paid 10.00, open 14.20 + 24.20
        self.assert_in_all(self.ok("doc", "statement", self.customer),
                           "EUR 48.40", "EUR 10.00", "EUR 38.40")

    def test_t1_a_R4_credit_limit_counts_eur_value(self):
        self.shop()
        # two USD orders are EUR 48.40 (USD 53.24), inside a limit of 50.00
        dollar = self.new_customer("Dollar Buyer", "--limit", "50.00")
        self.sold("USD", customer=dollar)
        self.sold("USD", customer=dollar)
        # two GBP orders are EUR 48.40 (GBP 41.14), over a limit of 45.00
        pound = self.new_customer("Pound Buyer", "--limit", "45.00")
        self.sold("GBP", customer=pound)
        order = self.draft("GBP", customer=pound)
        self.assertEqual(self.run_shop("order", "confirm", order, "--date", "2026-03-03")[0], 2)
        self.assertIn("draft", self.show(order))

    def test_t1_a_R4_loyalty_points_from_eur_value(self):
        order = self.sold("USD", (("C", 5),))
        self.sold("GBP", (("C", 5),))
        self.ok("return", order, 1, 1, "--date", "2026-03-10")
        # 100.00 + 100.00 - 20.00
        self.assertEqual(self.ok("customer", "points", self.customer).strip(), "180")

    def test_t1_a_R4_free_shipping_threshold_in_eur(self):
        self.shop(fee="5.00", free_above="100.00")
        # five C are EUR 100.00, not above 100.00, so the fee is due; USD 110.00 is above it
        order = self.sold("USD", (("C", 5),))
        self.assertIn("USD 5.50", self.show(order))
        # six C are EUR 120.00, above 110.00, so shipping is free; GBP 102.00 is not above it
        self.configure(free_above="110.00")
        order = self.sold("GBP", (("C", 6),))
        self.assertNotIn("GBP 4.25", self.show(order))

    def test_t1_a_R4_daily_report_in_eur(self):
        self.sold("USD", (("C", 5),))
        self.assert_in_all(self.ok("report", "daily"), "EUR 100.00", "EUR 21.00", "EUR 121.00")

    def test_t1_a_R4_cancel_takes_eur_value_back_out(self):
        order = self.sold("USD", (("C", 5),))
        self.sold()
        self.ok("order", "cancel", order)
        self.assert_in_all(self.ok("report", "daily"), "EUR 20.00", "EUR 4.20", "EUR 24.20")

    def test_t1_a_R4_return_takes_eur_value_out(self):
        order = self.sold("USD", (("C", 5),))
        self.ok("return", order, 1, 1, "--date", "2026-03-10")
        self.assert_in_all(self.ok("report", "daily"), "EUR 100.00", "EUR -20.00", "EUR -4.20")

    def test_t1_a_R4_rebuild_gives_the_same_daily_figures(self):
        order = self.sold("USD", (("C", 5),))
        self.ok("return", order, 1, 1, "--date", "2026-03-10")
        self.ok("maintenance", "rebuild")
        self.assert_in_all(self.ok("report", "daily"), "EUR 100.00", "EUR -20.00", "EUR -4.20")

    def test_t1_a_R4_verify_accepts_the_books_after_foreign_sales(self):
        order = self.sold("USD", (("C", 5),))
        self.ok("pay", order, "11.00", "--date", "2026-03-04")
        self.ok("return", order, 1, 1, "--date", "2026-03-10")
        self.assertEqual(self.ok("maintenance", "verify").strip(), "The books are fine.")
