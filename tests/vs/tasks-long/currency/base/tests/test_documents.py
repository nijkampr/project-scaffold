from _support import ShopCase

from shop import api


class DocumentTests(ShopCase):

    def test_invoice(self):
        order = self.confirmed((("TEA", 4),))
        text = self.run_ok("doc", "invoice", order)
        self.assertIn("Invoice INV-000001", text)
        self.assertIn("Test Wholesale", text)
        self.assertIn("EUR 55.00", text)
        self.assertIn("VAT 21% on EUR 55.00:  EUR 11.55", text)
        self.assertIn("EUR 66.55", text)

    def test_confirmation_mail(self):
        order = self.confirmed((("TEA", 4),))
        text = self.run_ok("doc", "confirmation", order)
        self.assertTrue(text.startswith("Subject: Your order 1 with Test Wholesale"))
        self.assertIn("4 x Black tea: EUR 50.00", text)
        self.assertIn("To pay: EUR 66.55, before 2026-03-17", text)

    def test_reminder_mail(self):
        order = self.confirmed((("TEA", 4),))
        self.run_ok("pay", order, "6.55", "--date", "2026-03-04")
        text = self.run_ok("doc", "reminder", order)
        self.assertIn("Open:     EUR 60.00", text)
        self.assertIn("within 10 days", text)

    def test_statement_adds_orders(self):
        self.confirmed((("TEA", 4),))
        self.confirmed((("TEA", 4),))
        text = self.run_ok("doc", "statement", self.customer)
        self.assertIn("INV-000002", text)
        self.assertIn("EUR 133.10", text)

    def test_packing_slip_has_no_amounts(self):
        order = self.confirmed((("TEA", 4), ("MUG", 2)))
        text = self.run_ok("doc", "packing", order)
        self.assertIn("Units: 6", text)
        self.assertNotIn("EUR", text)

    def test_invoice_shows_discount_and_delivery_address(self):
        conn = api.connect(self.db)
        self.addCleanup(conn.close)
        api.add_address(conn, int(self.customer), "Dock 3", "Havenstad")
        order = self.draft((("TEA", 2),))
        self.run_ok("order", "discount", order, "1", "12.5")
        self.run_ok("order", "confirm", order, "--date", "2026-03-03")
        text = self.run_ok("doc", "invoice", order)
        self.assertIn("Dock 3", text)
        self.assertIn("12.5%", text)
        self.assertIn("EUR 21.87", text)
