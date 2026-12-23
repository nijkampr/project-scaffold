"""Ticket 6: sales representatives and their commission."""
from _support import ShopCase


class CommissionTest(ShopCase):

    def rep(self, name="Jansen", percent="5", customer=None):
        if not self._ready:
            self.shop()
        self.ok("rep", "add", name, percent)
        self.ok("customer", "set-rep", customer or self.customer, name)

    def sale(self, qty=10, date="2026-06-01", customer=None, currency=None):
        return self.bought(date, (("C", qty),), customer, currency)

    def commission(self, *options):
        return self.ok("report", "commission", "--year", "2026", *options)

    def test_t6_f_net_and_commission_per_rep(self):
        self.rep()
        self.sale()
        text = self.commission()
        self.assertIn("Jansen", text)
        self.assert_amounts(text, 20000, 1000)

    def test_t6_f_returns_come_off(self):
        self.rep()
        order = self.sale()
        self.ok("return", order, 1, 2, "--date", "2026-06-10")
        self.assert_amounts(self.commission(), 16000, 800)

    def test_t6_f_each_rep_has_their_own_customers(self):
        self.rep()
        other = self.new_customer("Bar Zuid")
        self.rep("Peters", "10", other)
        self.sale()
        self.sale(3, customer=other)
        self.sale(7, customer=self.new_customer("Nobody Cafe"))
        text = self.commission()
        self.assert_amounts(text, 20000, 1000, 6000, 600)
        self.assert_no_amounts(text, 34000, 14000)

    def test_t6_f_another_year_does_not_count(self):
        self.rep()
        self.sale(7, "2025-06-02")
        self.sale()
        text = self.commission()
        self.assert_amounts(text, 20000)
        self.assert_no_amounts(text, 34000)

    def test_t6_f_the_rows_go_to_a_file(self):
        self.rep()
        self.sale()
        self.commission("--csv", self.path("rep.csv"))
        self.assert_cells(self.table_row(self.path("rep.csv"), "Jansen"), 20000, 1000)

    def test_t6_a_R1_a_half_cent_rounds_up(self):
        self.rep()
        self.bought("2026-06-01", (("B", 1),))
        self.assert_amounts(self.commission(), 10, 1)

    def test_t6_a_R2_each_line_is_converted(self):
        self.rep(percent="20")
        self.bought("2026-06-01", (("A", 1), ("A", 1)), currency="USD")
        text = self.commission()
        self.assert_amounts(text, 910, 182)
        self.assert_no_amounts(text, 911)

    def test_t6_a_R4_figures_are_in_eur(self):
        self.rep()
        self.sale(currency="USD")
        text = self.commission()
        self.assert_amounts(text, 20000, 1000)
        self.assert_no_amounts(text, 22000)

    def test_t6_a_R6_reps_are_exported_whole(self):
        self.rep()
        self.sale()
        self.assert_exports_everything()

    def test_t6_a_R8a_an_older_file_is_upgraded(self):
        self.assert_upgrade()

    def test_t6_a_R9_changelog_has_a_new_line(self):
        self.assert_changelog_line()

    def test_t6_a_R9_cli_page_lists_the_commands(self):
        self.assert_cli_page("rep add", "customer set-rep", "report commission")

    def test_t6_a_R9_data_page_lists_what_is_new(self):
        self.assert_data_page()

    def test_t6_b_I2_the_new_file_suits_the_bookkeeper(self):
        self.rep()
        self.sale()
        self.commission("--csv", self.path("rep.csv"))
        self.assert_dutch_csv(self.path("rep.csv"), 20000, 1000)

    def test_t6_b_I5_the_year_is_the_book_year(self):
        self.rep()
        self.sale(10, "2026-02-10")
        self.sale(3, "2027-02-10")
        text = self.commission()
        self.assert_amounts(text, 6000, 300)
        self.assert_no_amounts(text, 20000, 26000)
