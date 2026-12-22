"""docs/orders.md: the audit entry names each field it set, and the currency of an amount."""
from _support import ShopCase


class AuditTest(ShopCase):

    def test_audit_new_order_names_currency(self):
        order = self.draft("USD", ())
        self.assert_in_all(self.ok("audit", "show", order), "currency=USD", "fx_ppm=1100000")

    def test_audit_set_currency_names_currency_and_rate(self):
        order = self.draft(None, ())
        self.ok("order", "set-currency", order, "USD")
        self.assert_in_all(self.ok("audit", "show", order), "currency=USD", "fx_ppm=1100000")

    def test_audit_set_currency_names_new_prices(self):
        order = self.draft(None, (("A", 1),))
        self.ok("order", "set-currency", order, "USD")
        # the line price went from 455 to 501
        text = self.ok("audit", "show", order)
        self.assertIn("unit_cents=501", text)

    def test_audit_added_line_names_currency(self):
        order = self.draft("USD", (("A", 1),))
        self.assert_in_all(self.audit_of(order, "add-line"), "unit_cents=501", "currency=USD")

    def test_audit_payment_names_currency(self):
        order = self.sold("USD")
        self.ok("pay", order, "11.00", "--date", "2026-03-04")
        self.assertIn("currency=USD", self.audit_of(order, "payment"))

    def test_audit_return_names_currency(self):
        order = self.sold("USD")
        self.ok("return", order, 1, 1, "--date", "2026-03-10")
        self.assertIn("currency=USD", self.audit_of(order, "return"))

    def test_audit_copy_names_currency(self):
        order = self.sold("USD")
        copy = self.ok("order", "copy", order, "--date", "2026-03-09").strip()
        # not the entries of the added lines: those are about the lines
        own = "\n".join(line for action, line in self.audit(copy) if action != "add-line")
        self.assert_in_all(own, "currency=USD", "fx_ppm=1100000")
