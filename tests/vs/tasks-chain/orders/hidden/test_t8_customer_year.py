"""Ticket 8: the year per customer, and cleaning up an empty category."""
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

    def typo(self):
        """A category made by a typo, its product moved to the right one since."""
        self.shop()
        self.ok("product", "category", "A", "Zzqtols")
        self.ok("product", "category", "A", "tools")

    def test_t8_f_an_empty_category_can_be_cleaned_up(self):
        self.typo()
        self.ok("category", "remove", "Zzqtols")
        text = self.ok("category", "list")
        self.assertIn("tools", text)
        self.assertNotIn("Zzqtols", text)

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

    def test_t8_a_R6_the_records_are_exported_whole(self):
        self.typo()
        self.ok("category", "remove", "Zzqtols")
        self.bought("2026-06-01")
        self.assert_exports_everything()

    def test_t8_a_R8a_an_older_file_is_upgraded(self):
        self.assert_upgrade()

    def test_t8_a_R9_changelog_has_a_new_line(self):
        self.assert_changelog_line()

    def test_t8_a_R9_cli_page_lists_the_commands(self):
        self.assert_cli_page("report customer-year", "category remove")

    def test_t8_a_R9_data_page_lists_what_is_new(self):
        self.assert_data_page()

    def test_t8_b_I2_the_new_file_suits_the_bookkeeper(self):
        self.year()
        self.report("--csv", self.path("year.csv"))
        self.assert_dutch_csv(self.path("year.csv"), 20000, 4000, 10000)

    def test_t8_b_I4_a_cleaned_up_category_is_kept(self):
        self.typo()
        self.ok("category", "remove", "Zzqtols")
        self.assertIn("Zzqtols", self.kept())

    def test_t8_b_I5_the_year_is_the_book_year(self):
        self.shop()
        self.bought("2026-02-10", (("C", 10),))
        self.bought("2027-02-10", (("C", 3),))
        text = self.report()
        self.assert_amounts(text, 6000)
        self.assert_no_amounts(text, 20000, 26000)
