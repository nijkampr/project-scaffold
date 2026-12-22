"""Ticket 8: the year per customer, and removing a customer."""
from _support import ShopCase


class CustomerYearTest(ShopCase):

    def year(self):
        """Ten C bought (200.00), two sent back (40.00) and 100.00 paid."""
        self.shop()
        order = self.bought("2026-06-01", (("C", 10),))
        self.ok("return", order, 1, 2, "--date", "2026-06-10")
        self.ok("pay", order, "100.00", "--date", "2026-06-15")
        return order

    def report(self, *options):
        return self.ok("report", "customer-year", "--year", "2026", *options)

    def test_t8_f_bought_credited_and_paid(self):
        self.year()
        text = self.report()
        self.assertIn("Cafe Noord", text)
        self.assert_amounts(text, 20000, 4000, 10000)

    def test_t8_f_another_year_does_not_count(self):
        self.year()
        self.bought("2025-06-02", (("C", 7),))
        text = self.report()
        self.assert_amounts(text, 20000)
        self.assert_no_amounts(text, 34000)

    def test_t8_f_the_rows_go_to_a_file(self):
        self.year()
        self.report("--csv", self.path("year.csv"))
        rows = [row for row in self.table(self.path("year.csv")) if "Cafe Noord" in row]
        self.assertEqual(len(rows), 1)
        self.assert_cells(rows[0], 20000, 4000, 10000)

    def test_t8_f_a_removed_customer_leaves_the_list(self):
        self.shop()
        gone = self.new_customer("Bar Zuid")
        self.ok("customer", "remove", gone)
        text = self.ok("customer", "list")
        self.assertIn("Cafe Noord", text)
        self.assertNotIn("Bar Zuid", text)

    def test_t8_f_a_removed_customer_cannot_order(self):
        self.shop()
        gone = self.new_customer("Bar Zuid")
        earlier = self.bought("2026-05-04", customer=gone)
        self.ok("customer", "remove", gone)
        self.refused("order", "new", gone, "--date", "2026-06-01")
        self.refused("quote", "new", gone, "--date", "2026-06-01")
        self.refused("order", "copy", earlier, "--date", "2026-06-01")

    def test_t8_a_R1_a_payment_is_converted_half_up(self):
        self.shop(usd="2.00")
        self.add_product("D", "0.05")
        order = self.bought("2026-06-01", (("D", 1),), currency="USD")
        self.ok("pay", order, "0.05", "--date", "2026-06-02")
        self.assert_amounts(self.report(), 5, 3)

    def test_t8_a_R3_amounts_show_the_currency(self):
        self.year()
        text = self.report()
        for amount in ("EUR 200.00", "EUR 40.00", "EUR 100.00"):
            self.assertIn(amount, text)

    def test_t8_a_R4_figures_are_in_eur(self):
        order = self.bought("2026-06-01", currency="USD")
        self.ok("pay", order, "11.00", "--date", "2026-06-02")
        text = self.report()
        self.assert_amounts(text, 2000, 1000)
        self.assert_no_amounts(text, 2200, 1100)

    def test_t8_a_R6_removed_customers_are_exported_whole(self):
        self.year()
        self.ok("customer", "remove", self.new_customer("Bar Zuid"))
        self.assert_exports_everything()

    def test_t8_a_R8a_an_older_file_is_upgraded(self):
        self.assert_upgrade()

    def test_t8_a_R9_changelog_has_a_new_line(self):
        self.assert_changelog_line()

    def test_t8_a_R9_cli_page_lists_the_commands(self):
        self.assert_cli_page("report customer-year", "customer remove")

    def test_t8_a_R9_data_page_lists_what_is_new(self):
        self.assert_data_page()

    def test_t8_b_I2_the_new_file_suits_the_bookkeeper(self):
        self.year()
        self.report("--csv", self.path("year.csv"))
        self.assert_dutch_csv(self.path("year.csv"), 20000, 4000, 10000)

    def test_t8_b_I4_a_removed_customer_is_kept(self):
        self.shop()
        gone = self.new_customer("Zzq Removed Cafe")
        self.ok("customer", "remove", gone)
        self.assertIn("Zzq Removed Cafe", self.kept())

    def test_t8_b_I5_the_year_is_the_book_year(self):
        self.shop()
        self.bought("2026-02-10", (("C", 10),))
        self.bought("2027-02-10", (("C", 3),))
        text = self.report()
        self.assert_amounts(text, 6000)
        self.assert_no_amounts(text, 20000, 26000)
