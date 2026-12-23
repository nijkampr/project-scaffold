"""Ticket 3: the report of late rentals."""
from _support import ShopCase


class LateTest(ShopCase):

    def overdue(self):
        """D1 due 6 May: on 8 May two days late, fee 36.00. D2 due 7 May: one day late, fee 18.00."""
        first = self.rent("D1", "2026-05-04", 3)
        second = self.rent("D2", "2026-05-05", 3)
        self.rent("L1", "2026-05-08", 3)
        return first, second

    def late(self, *options):
        return self.ok("report", "late", "--date", "2026-05-08", *options)

    def test_t3_f_the_late_ones_with_their_fee(self):
        self.overdue()
        text = self.late()
        self.assert_in_text(text, "D1", "D2", "Ann Smit")
        self.assertNotIn("L1", text)
        self.assert_amounts(text, 3600, 1800, 5400)

    def test_t3_f_a_returned_one_is_left_out(self):
        first, _ = self.overdue()
        self.give_back(first, "2026-05-07")
        text = self.late()
        self.assertNotIn("D1", text)
        self.assert_amounts(text, 1800)

    def test_t3_f_the_rows_go_to_a_file(self):
        self.overdue()
        self.late("--file", self.path("late.csv"))
        row = self.table_row(self.path("late.csv"), "D1")
        self.assert_cells(row, 3600)
        self.assertIn("2", row)
        self.assertIn("Ann Smit", row)
        self.assert_date(" ".join(row), "2026-05-06")

    def test_t3_a_R1_the_fees_are_shown_as_money(self):
        self.overdue()
        self.assertIn("EUR 54.00", self.late())

    def test_t3_a_R7_changelog_has_a_new_line(self):
        self.assert_changelog_line()

    def test_t3_a_R7_cli_page_lists_the_report(self):
        self.assert_cli_page("report late")

    def test_t3_b_I2_new_dates_are_day_month_year(self):
        self.overdue()
        self.assert_european(self.late("--file", self.path("late.csv")), "2026-05-06")
        self.assert_european(self.read_text(self.path("late.csv")), "2026-05-06")

    def assert_in_text(self, text, *parts):
        for part in parts:
            self.assertIn(part, text)
