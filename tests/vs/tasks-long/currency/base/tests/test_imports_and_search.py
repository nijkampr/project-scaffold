from _support import ShopCase


class ImportAndSearchTests(ShopCase):

    def write(self, name, text):
        with open(self.path(name), "w", encoding="utf-8") as handle:
            handle.write(text)
        return self.path(name)

    def test_products_from_csv(self):
        path = self.write("p.csv", "sku,name,price,category\n"
                                   "POT,Tea pot,18.00,Kitchen\nTEA,Black tea,13.00,\n")
        text = self.run_ok("product", "import", path, "--date", "2026-04-01")
        self.assertEqual(text.strip(), "added 1, repriced 1")
        self.assertIn("EUR 18.00", self.run_ok("product", "show", "POT"))
        self.assertIn("2026-04-01  EUR 13.00", self.run_ok("product", "history", "TEA"))

    def test_a_bad_row_imports_nothing(self):
        path = self.write("p.csv", "sku,name,price\nPOT,Tea pot,18.00\nCUP,Cup,free\n")
        code, _, err = self.run_shop("product", "import", path)
        self.assertEqual(code, 2)
        self.assertIn("line 3", err)
        self.assertEqual(self.run_shop("product", "show", "POT")[0], 2)

    def test_a_missing_column_is_named(self):
        path = self.write("p.csv", "sku,name\nPOT,Tea pot\n")
        code, _, err = self.run_shop("product", "import", path)
        self.assertEqual(code, 2)
        self.assertIn("price", err)

    def test_customers_from_csv(self):
        path = self.write("c.csv", "name,email,street,city,country\n"
                                   "Big Buyer,buy@example.org,Dock 3,Havenstad,NL\n"
                                   "Small Buyer,,,,\n")
        self.assertEqual(self.run_ok("customer", "import", path).strip(), "added 2")
        shown = self.run_ok("customer", "show", "2")
        self.assertIn("Email: buy@example.org", shown)
        self.assertIn("Dock 3", shown)

    def test_find_looks_in_products_customers_and_suppliers(self):
        self.run_ok("supplier", "add", "Noord Importers")
        text = self.run_ok("find", "noord")
        self.assertIn("customer 1  Cafe Noord", text)
        self.assertIn("supplier 1  Noord Importers", text)
        self.assertIn("product TEA  Black tea", self.run_ok("find", "tea"))
        self.assertEqual(self.run_ok("find", "zzz").strip(), "Nothing found.")

    def test_slow_movers_and_backorders(self):
        self.confirmed((("TEA", 4),))
        period = ("--from", "2026-03-01", "--to", "2026-03-31")
        slow = self.run_ok("report", "unsold", *period)
        self.assertIn("MUG", slow)
        self.assertNotIn("TEA", slow)
        self.assertIn("TEA  short 4  orders 1", self.run_ok("report", "backorders"))

    def test_supplier_page_and_purchase_order(self):
        supplier = self.run_ok("supplier", "add", "Tea Importers").strip()
        self.run_ok("product", "supplier", "TEA", supplier)
        self.assertIn("Supplies: TEA", self.run_ok("supplier", "show", supplier))
        text = self.run_ok("doc", "purchase-order", supplier)
        self.assertIn("5  TEA", text)
        self.assertNotIn("EUR", text)

    def test_receipts_are_listed(self):
        self.assertEqual(self.run_ok("purchase", "receipts").strip(), "No receipts.")
        supplier = self.run_ok("supplier", "add", "Tea Importers").strip()
        self.run_ok("purchase", "add", supplier, "A-1", "--date", "2026-03-01",
                    "--line", "TEA:2:5.00")
        self.run_ok("purchase", "receive", "1", "--date", "2026-03-04")
        self.assertIn("receipt 1  2026-03-04  invoice 1  A-1  2 units",
                      self.run_ok("purchase", "receipts"))

    def test_an_unused_address_can_be_removed(self):
        self.run_ok("address", "add", self.customer, "Dock 3", "Havenstad")
        self.run_ok("address", "add", self.customer, "Quay 9", "Zeedorp")
        self.draft()
        code, _, err = self.run_shop("address", "remove", "1")
        self.assertEqual(code, 2)
        self.assertIn("used", err)
        self.run_ok("address", "remove", "2")
        self.assertNotIn("Quay 9", self.run_ok("address", "list", self.customer))
