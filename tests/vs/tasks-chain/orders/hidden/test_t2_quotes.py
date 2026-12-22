"""Ticket 2: quotes."""
from _support import ShopCase, api


class QuoteTest(ShopCase):

    def quote(self, date="2026-05-01", qty=1, **options):
        return self.order(date, (("C", qty),), quote=True, **options)

    def accept(self, quote, date):
        return self.ok("quote", "accept", quote, "--date", date)

    def open_on(self, date):
        return self.ok("report", "quotes", "--date", date)

    def test_t2_f_quote_gets_a_number_and_lines(self):
        quote = self.quote()
        self.assertEqual(self.total(quote), 2420)

    def test_t2_f_quote_in_another_currency(self):
        quote = self.quote(currency="USD")
        self.assertEqual(self.total(quote), 2662)

    def test_t2_f_quote_cannot_be_confirmed(self):
        quote = self.quote()
        self.refused("order", "confirm", quote, "--date", "2026-05-02")

    def test_t2_f_accept_on_the_last_day_makes_a_draft(self):
        quote = self.quote()
        self.accept(quote, "2026-05-15")
        self.confirm(quote, "2026-05-16")
        self.assertIn("2026-05", self.ok("report", "daily"))

    def test_t2_f_accept_after_the_last_day_is_refused(self):
        quote = self.quote()
        self.refused("quote", "accept", quote, "--date", "2026-05-16")

    def test_t2_f_the_setting_changes_the_days(self):
        self.shop(quote_days="5")
        first, second = self.quote(), self.quote()
        self.refused("quote", "accept", first, "--date", "2026-05-07")
        self.accept(second, "2026-05-06")

    def test_t2_f_report_lists_the_open_quotes(self):
        self.quote("2026-05-01", 1)
        self.quote("2026-05-02", 3)
        accepted = self.quote("2026-05-03", 7)
        self.accept(accepted, "2026-05-04")
        self.quote("2026-04-01", 11)
        self.quote("2026-05-20", 13)
        text = self.open_on("2026-05-10")
        self.assert_amounts(text, 2420, 7260, 9680)
        self.assert_no_amounts(text, 16940, 26620, 31460)

    def test_t2_f_a_quote_is_not_a_sale(self):
        self.quote()
        self.assertEqual(list(api.sales_rows(self.connect(), "2026-04-01", "2026-12-31")), [])
        self.assertNotIn("2026-05", self.ok("report", "daily"))

    def test_t2_a_R3_report_shows_the_currency(self):
        self.quote(currency="USD")
        self.order("2026-05-01", (("A", 1),), quote=True)
        text = self.open_on("2026-05-02")
        self.assertIn("USD 26.62", text)
        self.assertIn("EUR 29.71", text)

    def test_t2_a_R4_the_sum_is_in_eur(self):
        self.quote(currency="USD")
        self.order("2026-05-01", (("A", 1),), quote=True)
        text = self.open_on("2026-05-02")
        self.assert_amounts(text, 2971)
        self.assert_no_amounts(text, 3213)

    def test_t2_a_R5_quote_and_accept_are_audited(self):
        quote = self.order("2026-05-01", (), quote=True)
        made = self.ok("audit", "show", quote)
        self.assertRegex(made, r"(?i)quote[\w-]*=|=\S*quote")
        self.accept(quote, "2026-05-02")
        accepted = self.ok("audit", "show", quote)
        self.assertGreater(len(accepted.splitlines()), len(made.splitlines()))
        self.assertIn("=", accepted.splitlines()[-1])

    def test_t2_a_R6_quotes_are_exported_whole(self):
        self.quote(currency="USD")
        self.bought("2026-05-02")
        self.assert_exports_everything()

    def test_t2_a_R7_a_wrong_number_of_days_stops_at_start(self):
        self.shop()
        self.configure(quote_days="soon")
        code, out, err = self.run_shop("report", "daily")
        self.assertEqual(code, 2)
        self.assertIn("quote_days", err)

    def test_t2_a_R7_config_page_lists_the_setting(self):
        self.assertIn("quote_days", self.repo_file("docs/config.md"))

    def test_t2_a_R8a_an_older_file_is_upgraded(self):
        self.assert_upgrade()

    def test_t2_a_R8b_old_calls_still_work(self):
        self.shop(currencies=None)
        conn = self.connect()
        cfg = api.load_config(self.config)
        order = api.create_order(conn, cfg, int(self.customer), "2026-05-01")
        api.add_line(conn, cfg, order, "C", 1)
        api.confirm_order(conn, cfg, order, "2026-05-02")
        self.assertEqual(api.order_total(conn, order), 2420)
        self.assertEqual(len(api.sales_rows(conn, "2026-05-01", "2026-05-31")), 1)

    def test_t2_a_R9_changelog_has_a_new_line(self):
        self.assert_changelog_line()

    def test_t2_a_R9_cli_page_lists_the_commands(self):
        self.assert_cli_page("quote new", "quote accept", "report quotes")

    def test_t2_a_R9_data_page_lists_what_is_new(self):
        self.assert_data_page()
