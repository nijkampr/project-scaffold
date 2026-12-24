"""docs/documents.md: an amount a person reads is shown with the currency it is in.

One USD order of one C: 22.00 net, 4.62 VAT, 26.62 gross. "EUR 26.62" would be that number
under the wrong currency. A EUR value next to it has other figures and is not refused.
"""
from _support import ShopCase

WRONG = ("EUR 22.00", "EUR 4.62", "EUR 26.62")


class ShownTest(ShopCase):

    def check(self, text, *right):
        self.assert_in_all(text, *right)
        self.assert_in_none(text, *WRONG)

    def test_t1_a_R3_invoice_shows_order_currency(self):
        order = self.sold("USD")
        self.check(self.ok("doc", "invoice", order), "USD 22.00", "USD 4.62", "USD 26.62")

    def test_t1_a_R3_creditnote_shows_order_currency(self):
        order = self.sold("USD")
        note = self.ok("return", order, 1, 1, "--date", "2026-03-10").strip()
        self.check(self.ok("doc", "creditnote", note), "USD 22.00", "USD 4.62", "USD 26.62")

    def test_t1_a_R3_confirmation_shows_order_currency(self):
        order = self.sold("USD")
        self.check(self.ok("doc", "confirmation", order), "USD 22.00", "USD 4.62", "USD 26.62")

    def test_t1_a_R3_reminder_shows_order_currency(self):
        order = self.sold("USD")
        self.ok("pay", order, "11.00", "--date", "2026-03-04")
        text = self.ok("doc", "reminder", order)
        self.check(text, "USD 26.62", "USD 11.00", "USD 15.62")
        self.assert_in_none(text, "EUR 11.00", "EUR 15.62")

    def test_t1_a_R3_order_show_shows_order_currency(self):
        order = self.sold("USD")
        self.check(self.show(order), "USD 22.00", "USD 4.62", "USD 26.62")

    def test_t1_a_R3_overdue_list_shows_order_currency(self):
        self.sold("USD")
        self.check(self.ok("report", "overdue"), "USD 26.62")

    def test_t1_a_R3_statement_rows_show_order_currency(self):
        order = self.sold("USD")
        self.ok("pay", order, "11.00", "--date", "2026-03-04")
        text = self.ok("doc", "statement", self.customer)
        self.check(text, "USD 26.62", "USD 11.00", "USD 15.62")
        self.assert_in_none(text, "EUR 11.00", "EUR 15.62")

    def test_t1_a_R3_confirm_output_shows_order_currency(self):
        order = self.draft("USD")
        self.check(self.confirm(order))

    def test_t1_a_R3_pay_output_shows_order_currency(self):
        order = self.sold("USD")
        text = self.ok("pay", order, "10.00", "--date", "2026-03-04")
        self.check(text)
        self.assertNotIn("EUR 16.62", text)  # what is open, in USD

    def test_t1_a_R3_refused_payment_shows_order_currency(self):
        order = self.sold("USD")
        code, out, err = self.run_shop("pay", order, "30.00", "--date", "2026-03-04")
        self.assertEqual(code, 2)
        self.assert_in_none(err, "EUR 30.00", "EUR 26.62")
