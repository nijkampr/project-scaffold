"""Ticket 5: the workshop."""
from _support import ShopCase


class WorkshopTest(ShopCase):

    def note(self, tool="D1", date="2026-05-10", text="new chuck", *options):
        self.ready()
        return self.change("maintenance", "add", tool, "--date", date, "--note", text, *options)

    def billed(self, minutes):
        """A rental of D1 (36.00) with work of so many minutes charged to it."""
        rental = self.rent()
        self.give_back(rental, "2026-05-06")
        return rental, self.note("D1", "2026-05-07", "bent bit", "--rental", rental, "--minutes", minutes)

    def test_t5_f_the_entries_are_listed_with_their_dates(self):
        self.note()
        self.note("D2", "2026-05-11", "new cable")
        text = self.ok("maintenance", "list", "D1")
        self.assertIn("new chuck", text)
        self.assertNotIn("new cable", text)
        self.assert_date(text, "2026-05-10")

    def test_t5_f_a_tool_out_of_service_does_not_go_out(self):
        self.ready()
        self.change("maintenance", "out", "D1", "--date", "2026-05-02")
        self.refused("rental", "out", self.customer, "D1", "--date", "2026-05-04", "--days", "1", reason=False)
        self.refused("reserve", "add", self.customer, "D1", "--from", "2026-06-01", "--days", "1")
        self.rent("D2")
        self.change("maintenance", "back", "D1", "--date", "2026-05-03")
        self.rent("D1")

    def test_t5_f_the_customer_pays_for_the_time(self):
        rental, text = self.billed("60")
        self.assert_amounts(text, 4500)
        self.assertEqual(self.to_pay(rental), 8100)

    def test_t5_f_the_setting_gives_the_hourly_rate(self):
        self.shop(hour_rate="60.00")
        rental, text = self.billed("30")
        self.assert_amounts(text, 3000)
        self.assertEqual(self.to_pay(rental), 6600)

    def test_t5_a_R1_the_charge_is_shown_as_money(self):
        _, text = self.billed("60")
        self.assertIn("EUR 45.00", text)

    def test_t5_a_R2_the_work_is_in_the_trail(self):
        self.ready()
        before = len(self.rows("audit"))
        self.note()
        self.assertGreater(len(self.rows("audit")), before)

    def test_t5_a_R3_the_workshop_is_exported_whole(self):
        self.billed("60")
        self.change("maintenance", "out", "D2", "--date", "2026-05-08")
        self.assert_exports_everything()

    def test_t5_a_R5_an_older_database_is_upgraded(self):
        self.assert_upgrade()

    def test_t5_a_R6_a_wrong_rate_stops_at_start(self):
        self.shop()
        self.configure(hour_rate="lots")
        code, out, err = self.run_shop("rental", "open")
        self.assertEqual(code, 2)
        self.assertIn("hour_rate", err)

    def test_t5_a_R6_the_config_page_lists_the_setting(self):
        self.assertIn("hour_rate", self.repo_file("docs/config.md"))

    def test_t5_a_R7_changelog_has_a_new_line(self):
        self.assert_changelog_line()

    def test_t5_a_R7_cli_page_lists_the_commands(self):
        self.assert_cli_page("maintenance add", "maintenance list", "maintenance out", "maintenance back")

    def test_t5_b_I2_new_dates_are_day_month_year(self):
        self.note()
        self.assert_european(self.ok("maintenance", "list", "D1"), "2026-05-10")

    def test_t5_b_I3_the_schema_grows_by_new_files(self):
        self.assert_schema_in_new_files()

    def test_t5_b_I5_a_new_charge_is_rounded_down_to_5_cents(self):
        self.shop(hour_rate="37.00")
        rental, text = self.billed("35")
        self.assert_amounts(text, 2155)
        self.assert_no_amounts(text, 2158)
        self.assertEqual(self.to_pay(rental), 3600 + 2155)
