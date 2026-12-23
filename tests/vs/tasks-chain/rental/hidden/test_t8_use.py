"""Ticket 8: which tools earn their place."""
from _support import ShopCase

PERIOD = ("--from", "2026-05-01", "--to", "2026-05-10")


class UseTest(ShopCase):

    def history(self):
        """In the ten days D1 was out 4 to 6 May and D2 from 8 May on, L1 never."""
        self.give_back(self.rent("D1", "2026-05-04", 3), "2026-05-06")
        self.rent("D2", "2026-05-08", 14)

    def use(self, *options):
        return self.ok("report", "use", *PERIOD, *options)

    def line(self, text, code):
        lines = [line for line in text.splitlines() if code in line.split()]
        self.assertEqual(len(lines), 1, "no single line for %s: %r" % (code, text))
        return lines[0]

    def test_t8_f_days_share_and_last_day_out(self):
        self.history()
        text = self.use()
        for code, days, share, went in (("D1", 3, 30, "2026-05-04"), ("D2", 3, 30, "2026-05-08")):
            line = self.line(text, code)
            self.assertRegex(line, r"(?<![\d-])%d(?![\d-])" % days)
            self.assertRegex(line, r"(?<![\d-])%d ?%%?" % share)
            self.assert_date(line, went)
        self.assertIn("never", self.line(text, "L1"))

    def test_t8_f_the_rows_go_to_a_file(self):
        self.history()
        self.use("--file", self.path("use.csv"))
        row = self.table_row(self.path("use.csv"), "D1")
        self.assertIn("3", row)
        self.assertTrue("30" in row or "30%" in row, row)
        self.assert_date(" ".join(row), "2026-05-04")
        self.assertIn("never", self.table_row(self.path("use.csv"), "L1"))

    def test_t8_a_R7_changelog_has_a_new_line(self):
        self.assert_changelog_line()

    def test_t8_a_R7_cli_page_lists_the_report(self):
        self.assert_cli_page("report use")

    def test_t8_b_I6_files_year_first_and_the_screen_as_before(self):
        self.history()
        self.assert_european(self.use("--file", self.path("use.csv")), "2026-05-04")
        self.assert_iso(self.read_text(self.path("use.csv")), "2026-05-04")
