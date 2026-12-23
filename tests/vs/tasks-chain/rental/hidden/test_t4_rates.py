"""Ticket 4: the yearly price change."""
from _support import ShopCase

UP = ("rates", "raise", "drills", "5", "--date", "2026-05-01")


class RatesTest(ShopCase):

    def up(self, group="drills"):
        self.ready()
        return self.change("rates", "raise", group, "5", "--date", "2026-05-01")

    def listing(self):
        return {line.split()[0]: line for line in self.ok("tool", "list").splitlines()}

    def test_t4_f_the_rates_of_the_group_go_up(self):
        self.up()
        rows = self.listing()
        for code in ("D1", "D2"):
            self.assert_amounts(rows[code], 1260, 5040)
        self.assert_amounts(rows["L1"], 1000, 4000)

    def test_t4_f_prints_old_and_new_per_tool(self):
        text = self.up()
        for code in ("D1", "D2"):
            self.assertIn(code, text)
        self.assertNotIn("L1", text)
        self.assert_amounts(text, 1200, 1260, 4800, 5040)

    def test_t4_f_what_is_out_keeps_its_price(self):
        rental = self.rent()
        self.up()
        self.assertEqual(self.to_pay(rental), 3600)
        self.assertEqual(self.to_pay(self.rent("D2")), 3780)

    def test_t4_f_the_old_rates_stay_on_record(self):
        self.up()
        kept = [row for row in self.rows() if ("2026-05-01" in row or "01-05-2026" in row) and ("1200" in row or "12.00" in row)]
        self.assertTrue(kept, "no stored row with the old rate and the date")

    def test_t4_a_R1_rates_are_shown_as_money(self):
        self.assertIn("EUR 12.60", self.up())

    def test_t4_a_R2_the_change_is_in_the_trail(self):
        self.ready()
        before = set(self.rows("audit"))
        self.up()
        new = "\n".join(set(self.rows("audit")) - before)
        # one entry or several, but the change itself is in it and not only the reason for it
        self.assertRegex(new, r"drills|D1|1260|5040|12\.60|50\.40|'tool'|'group'|'tool_group'")

    def test_t4_a_R3_the_old_rates_are_exported_whole(self):
        self.up()
        self.assert_exports_everything()

    def test_t4_a_R5_an_older_database_is_upgraded(self):
        self.assert_upgrade()

    def test_t4_a_R7_changelog_has_a_new_line(self):
        self.assert_changelog_line()

    def test_t4_a_R7_cli_page_lists_the_command(self):
        self.assert_cli_page("rates raise")

    def test_t4_b_I1_a_new_change_asks_why(self):
        self.ready()
        self.assert_reason_asked(UP, lambda: self.ok("tool", "list"))

    def test_t4_b_I3_the_schema_grows_by_new_files(self):
        self.assert_schema_in_new_files()
