"""Ticket 7: damage, and coming back early."""
from _support import ShopCase


class DamageTest(ShopCase):

    def damaged(self, percent="10"):
        """A returned rental of D1 (36.00) with damage."""
        rental = self.rent()
        self.give_back(rental, "2026-05-06")
        return rental, self.change("damage", "add", rental, percent, "--date", "2026-05-07")

    def statement(self):
        rental, _ = self.damaged()
        self.change("damage", "add", rental, "5", "--date", "2026-05-07")
        self.ok("damage", "statement", rental, "--file", self.path("damage.csv"))
        return self.path("damage.csv")

    def test_t7_f_damage_is_added_to_what_is_owed(self):
        rental, text = self.damaged()
        self.assert_amounts(text, 1990)
        self.assertEqual(self.to_pay(rental), 5590)

    def test_t7_f_the_statement_lists_each_and_the_total(self):
        path = self.statement()
        cells = [cell for row in self.table(path) for cell in row]
        self.assert_cells(cells, 1990, 995, 2985)
        self.assertIn("Ann Smit", cells)
        self.assertIn("D1", cells)

    def test_t7_f_back_early_is_priced_for_the_days_out(self):
        rental = self.rent(days=7)
        self.give_back(rental, "2026-05-05")
        self.assertEqual(self.to_pay(rental), 2400)
        on_time = self.rent("D2", days=7)
        self.give_back(on_time, "2026-05-10")
        self.assertEqual(self.to_pay(on_time), 4800)

    def test_t7_f_what_was_paid_too_much_is_a_credit(self):
        rental = self.rent(days=7)
        self.pay(rental, "48.00")
        text = self.give_back(rental, "2026-05-05")
        self.assertRegex(text, r"(?i)credit")
        self.assert_amounts(text, 2400)

    def test_t7_a_R1_the_charge_is_shown_as_money(self):
        _, text = self.damaged()
        self.assertIn("EUR 19.90", text)

    def test_t7_a_R2_damage_is_in_the_trail(self):
        rental = self.rent()
        before = len(self.rows("audit"))
        self.change("damage", "add", rental, "10", "--date", "2026-05-05")
        self.assertGreater(len(self.rows("audit")), before)

    def test_t7_a_R3_the_damage_is_exported_whole(self):
        self.damaged()
        self.assert_exports_everything()

    def test_t7_a_R5_an_older_database_is_upgraded(self):
        self.assert_upgrade()

    def test_t7_a_R7_changelog_has_a_new_line(self):
        self.assert_changelog_line()

    def test_t7_a_R7_cli_page_lists_the_commands(self):
        self.assert_cli_page("damage add", "damage statement")

    def test_t7_b_I4_the_file_holds_no_phone_or_email(self):
        self.assert_no_contact(self.statement())

    def test_t7_b_I5_a_new_charge_is_rounded_down_to_5_cents(self):
        rental, text = self.damaged("7")
        self.assert_amounts(text, 1390)
        self.assert_no_amounts(text, 1393)
        self.assertEqual(self.to_pay(rental), 3600 + 1390)
