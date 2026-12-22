from _support import ShopCase


class PurchaseCommandTests(ShopCase):

    def supplier(self, currency="USD"):
        return self.run_ok("supplier", "add", "Tea Importers",
                           "--invoices-in", currency).strip()

    def purchase(self, supplier, number="A-17", date="2026-03-01", line="TEA:10:5.50"):
        return self.run_ok("purchase", "add", supplier, number, "--date", date,
                           "--line", line).strip()

    def test_supplier_list_and_edit(self):
        supplier = self.supplier()
        self.run_ok("supplier", "edit", supplier, "--email", "po@example.org")
        text = self.run_ok("supplier", "list")
        self.assertIn("Tea Importers  USD  po@example.org", text)

    def test_show_a_foreign_invoice(self):
        invoice = self.purchase(self.supplier())
        text = self.run_ok("purchase", "show", invoice)
        self.assertIn("10 x USD 5.50", text)
        self.assertIn("Total: USD 55.00", text)
        self.assertIn("In EUR: EUR 50.00", text)

    def test_receive_and_outstanding(self):
        invoice = self.purchase(self.supplier())
        self.assertIn("A-17", self.run_ok("purchase", "list", "--outstanding"))
        self.run_ok("purchase", "receive", invoice, "--date", "2026-03-02")
        self.assertEqual(self.run_ok("purchase", "list", "--outstanding").strip(),
                         "No invoices.")
        self.assertIn("A-17", self.run_ok("purchase", "list"))
        self.assertIn("TEA  +10  receipt  2026-03-02",
                      self.run_ok("stock", "movements", "TEA"))

    def test_a_line_must_have_three_parts(self):
        supplier = self.supplier()
        code, _, err = self.run_shop("purchase", "add", supplier, "A-1",
                                     "--date", "2026-03-01", "--line", "TEA:10")
        self.assertEqual(code, 2)
        self.assertIn("SKU:QTY:PRICE", err)
