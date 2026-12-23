"""Ticket 1: deposits."""
from _support import ShopCase


class DepositTest(ShopCase):

    def test_t1_f_the_deposit_is_kept_with_the_rental(self):
        self.assert_amounts(self.show(self.rent()), 5000)

    def test_t1_f_a_group_without_a_line_takes_none(self):
        rental = self.rent("L1")
        self.assert_no_amounts(self.show(rental), 5000)
        self.assert_no_amounts(self.ok("report", "deposits"), 5000)

    def test_t1_f_a_later_change_of_the_setting_leaves_it(self):
        rental = self.rent()
        self.configure(drills="80.00")
        self.assert_amounts(self.show(rental), 5000)
        self.assert_amounts(self.ok("report", "deposits"), 5000)

    def test_t1_f_what_is_owed_comes_off_the_deposit(self):
        text = self.give_back(self.rent(), "2026-05-06")
        self.assert_amounts(text, 3600, 1400)

    def test_t1_f_a_paid_rental_gets_it_all_back(self):
        rental = self.rent()
        self.pay(rental, "36.00")
        self.assert_amounts(self.give_back(rental, "2026-05-06"), 5000)

    def test_t1_f_never_less_than_nothing(self):
        self.shop(drills="10.00")
        rental = self.rent()
        self.assert_amounts(self.show(rental), 1000)
        text = self.give_back(rental, "2026-05-06")
        self.assert_amounts(text, 0)
        self.assertNotIn("-26.00", text)

    def test_t1_f_the_report_lists_what_is_out(self):
        self.shop(drills="20.00")
        first = self.rent("D1")
        self.rent("D2")
        self.assert_amounts(self.ok("report", "deposits"), 2000, 4000)
        self.give_back(first, "2026-05-06")
        text = self.ok("report", "deposits")
        self.assert_amounts(text, 2000)
        self.assert_no_amounts(text, 4000)

    def test_t1_a_R1_the_deposit_is_shown_as_money(self):
        self.rent()
        self.assertIn("EUR 50.00", self.ok("report", "deposits"))

    def test_t1_a_R3_the_deposits_are_exported_whole(self):
        self.rent()
        self.assert_exports_everything()

    def test_t1_a_R5_an_older_database_is_upgraded(self):
        self.assert_upgrade()

    def test_t1_a_R6_a_wrong_deposit_stops_at_start(self):
        self.shop()
        self.configure(drills="plenty")
        code, out, err = self.run_shop("rental", "open")
        self.assertEqual(code, 2)
        self.assertIn("deposits", err)

    def test_t1_a_R6_the_config_page_lists_the_section(self):
        self.assertIn("deposits", self.repo_file("docs/config.md"))

    def test_t1_a_R7_changelog_has_a_new_line(self):
        self.assert_changelog_line()

    def test_t1_a_R7_cli_page_lists_the_report(self):
        self.assert_cli_page("report deposits")
