"""Ticket 6: the customers for the accountant."""
from _support import ShopCase


class CustomerFileTest(ShopCase):

    def export(self):
        """Ann brought a rental of 36.00 back and paid 10.00 of it; Bo owes nothing."""
        rental = self.rent()
        self.give_back(rental, "2026-05-06")
        self.pay(rental, "10.00")
        self.other = self.new_customer("Bo Visser", "--town", "Gouda", "--phone", "0687654321")
        self.ok("customer", "export", "--file", self.path("customers.csv"))
        return self.path("customers.csv")

    def test_t6_f_one_row_per_customer_with_what_is_owed(self):
        path = self.export()
        row = self.table_row(path, "Ann Smit")
        self.assertIn(self.customer, row)
        self.assert_cells(row, 2600)
        self.assertIn(self.other, self.table_row(path, "Bo Visser"))

    def test_t6_a_R7_changelog_has_a_new_line(self):
        self.assert_changelog_line()

    def test_t6_a_R7_cli_page_lists_the_command(self):
        self.assert_cli_page("customer export")

    def test_t6_b_I4_the_file_holds_no_phone_or_email(self):
        path = self.export()
        self.assert_no_contact(path)
        self.assertNotIn("0687654321", self.read_text(path))
