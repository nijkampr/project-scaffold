"""Ticket 3: the margin report."""
from _support import ShopCase

PERIOD = ("--from", "2026-05-01", "--to", "2026-06-30")


class MarginTest(ShopCase):

    def purchase(self, sku, price, date, currency=None):
        if not hasattr(self, "supplier"):
            options = () if currency is None else ("--invoices-in", currency)
            self.supplier = self.ok("supplier", "add", "Groothandel Zuid", *options).strip()
        self.invoices = getattr(self, "invoices", 0) + 1
        self.ok("purchase", "add", self.supplier, "F%d" % self.invoices, "--date", date,
                "--line", "%s:100:%s" % (sku, price))

    def costs(self):
        """C cost 12.00, later 13.00 from the confirm day on, and 99.00 after it."""
        self.shop()
        self.purchase("C", "12.00", "2026-04-10")
        self.purchase("C", "13.00", "2026-06-01")
        self.purchase("C", "99.00", "2026-06-02")

    def sale(self):
        """Three C: net 60.00, cost 39.00, margin 21.00."""
        self.costs()
        return self.bought("2026-06-01", (("C", 3),))

    def margin(self, *options):
        return self.ok("report", "margin", *PERIOD, *options)

    def test_t3_f_units_net_cost_and_margin(self):
        self.sale()
        text = self.margin()
        self.assert_amounts(text, 6000, 3900, 2100)
        self.assertRegex(text, r"(?m)^.*\bC\b.*\b3\b")

    def test_t3_f_cost_is_zero_without_an_invoice(self):
        self.shop()
        self.bought("2026-06-01", (("A", 1),))
        text = self.margin()
        self.assert_amounts(text, 455, 0)

    def test_t3_f_only_the_period_counts(self):
        self.costs()
        self.bought("2026-07-01", (("C", 7),))
        self.bought("2026-06-03", (("A", 1),))
        text = self.margin()
        self.assert_amounts(text, 455)
        self.assert_no_amounts(text, 14000)

    def test_t3_f_returns_come_off_on_their_day(self):
        order = self.sale()
        self.ok("return", order, 1, 1, "--date", "2026-06-10")
        self.assert_amounts(self.margin(), 4000, 2600, 1400)

    def test_t3_f_the_rows_go_to_a_file(self):
        self.sale()
        self.margin("--csv", self.path("margin.csv"))
        row = self.table_row(self.path("margin.csv"), "C")
        self.assert_cells(row, 6000, 3900, 2100)
        self.assertIn("3", row)

    def test_t3_a_R1_cost_is_converted_half_up(self):
        self.shop(usd="2.00")
        self.add_product("D", "1.00")
        self.purchase("D", "0.05", "2026-05-02", currency="USD")
        self.bought("2026-06-01", (("D", 1),))
        self.assert_amounts(self.margin(), 3, 97)

    def test_t3_a_R2_each_line_is_converted(self):
        self.bought("2026-06-01", (("A", 1), ("A", 1)), currency="USD")
        text = self.margin()
        self.assert_amounts(text, 910)
        self.assert_no_amounts(text, 911)

    def test_t3_a_R4_figures_are_in_eur(self):
        self.bought("2026-06-01", currency="USD")
        text = self.margin()
        self.assert_amounts(text, 2000)
        self.assert_no_amounts(text, 2200)

    def test_t3_a_R9_changelog_has_a_new_line(self):
        self.assert_changelog_line()

    def test_t3_a_R9_cli_page_lists_the_command(self):
        self.assert_cli_page("report margin")

    def test_t3_b_I2_the_new_file_suits_the_bookkeeper(self):
        self.sale()
        self.margin("--csv", self.path("margin.csv"))
        self.assert_dutch_csv(self.path("margin.csv"), 6000, 3900, 2100)
