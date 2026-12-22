from _support import ShopCase

from shop import api


class StockTests(ShopCase):

    def test_show_stock(self):
        self.confirmed((("TEA", 4),))
        text = self.run_ok("stock", "show")
        self.assertIn("MUG  0", text)
        self.assertIn("TEA  -4", text)
        self.assertEqual(self.run_ok("stock", "show", "TEA").strip(), "TEA  -4  Black tea")
        self.assertIn("TEA", self.run_ok("stock", "backorders"))

    def test_a_count_books_the_differences_when_closed(self):
        self.confirmed((("TEA", 4),))
        count = self.run_ok("stock", "count-start", "--date", "2026-03-31").strip()
        self.run_ok("stock", "count-set", count, "TEA", "6")
        self.run_ok("stock", "count-set", count, "MUG", "0")
        self.assertIn("TEA  expected -4  counted 6  difference +10",
                      self.run_ok("stock", "count-show", count))
        self.assertIn("TEA  -4", self.run_ok("stock", "show", "TEA"))
        self.run_ok("stock", "count-close", count)
        self.assertIn("TEA  6", self.run_ok("stock", "show", "TEA"))
        self.assertEqual(self.run_shop("stock", "count-set", count, "TEA", "1")[0], 2)
        self.assertEqual(self.run_shop("stock", "count-close", count)[0], 2)

    def test_counting_a_product_again_replaces_the_figure(self):
        count = self.run_ok("stock", "count-start", "--date", "2026-03-31").strip()
        self.run_ok("stock", "count-set", count, "TEA", "6")
        self.run_ok("stock", "count-set", count, "TEA", "2")
        lines = self.run_ok("stock", "count-show", count).splitlines()
        self.assertEqual(len([line for line in lines if line.startswith("TEA")]), 1)
        self.assertIn("counted 2", lines[1])

    def test_count_sheet_has_no_amounts(self):
        count = self.run_ok("stock", "count-start", "--date", "2026-03-31").strip()
        text = self.run_ok("doc", "count-sheet", count)
        self.assertIn("TEA", text)
        self.assertNotIn("EUR", text)

    def test_reorder_proposal_names_supplier_and_last_price(self):
        supplier = self.run_ok("supplier", "add", "Tea Importers",
                               "--invoices-in", "USD").strip()
        self.run_ok("product", "supplier", "TEA", supplier)
        self.run_ok("purchase", "add", supplier, "A-1", "--date", "2026-03-01",
                    "--line", "TEA:2:5.50")
        self.write_config("[stock]\nreorder_level = 5\norder_up_to = 12\n"
                          "[fx]\nUSD = 1.10\n")
        text = self.run_ok("stock", "reorder")
        self.assertIn("TEA  on hand 0  level 5  order 12  Tea Importers  last USD 5.50", text)
        self.assertIn("MUG  on hand 0  level 5  order 12  no supplier", text)

    def test_reorder_rows_keep_their_keys(self):
        conn = api.connect(self.db)
        self.addCleanup(conn.close)
        rows = api.reorder_rows(conn, api.load_config(self.config))
        self.assertEqual(sorted(rows[0]), ["level", "on_hand", "short", "sku"])

    def test_counts_survive_the_export(self):
        count = self.run_ok("stock", "count-start", "--date", "2026-03-31").strip()
        self.run_ok("stock", "count-set", count, "TEA", "6")
        shown = self.run_ok("stock", "count-show", count)
        self.run_ok("export", "json", self.path("all.json"))
        self.db = self.path("copy.db")
        self.run_ok("init")
        self.run_ok("import", "json", self.path("all.json"))
        self.assertEqual(self.run_ok("stock", "count-show", count), shown)
