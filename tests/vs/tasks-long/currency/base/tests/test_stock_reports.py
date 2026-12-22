from _support import ShopCase

from shop import api

MARCH = ("--from", "2026-03-01", "--to", "2026-03-31")


class StockReportTests(ShopCase):

    def test_stock_value_at_selling_price(self):
        count = self.run_ok("stock", "count-start", "--date", "2026-03-01").strip()
        self.run_ok("stock", "count-set", count, "TEA", "2")
        self.run_ok("stock", "count-close", count)
        text = self.run_ok("report", "stock-value")
        self.assertIn("TEA  2 on hand  value EUR 25.00", text)
        self.assertIn("Total value EUR 25.00", text)

    def test_units_per_product(self):
        self.confirmed((("TEA", 4), ("MUG", 2)))
        order = self.confirmed((("TEA", 1),))
        self.run_ok("return", order, "1", "1", "--date", "2026-03-05")
        text = self.run_ok("report", "units", *MARCH)
        self.assertIn("TEA  sold 5  returned 1", text)
        self.assertIn("MUG  sold 2  returned 0", text)

    def test_movements_in_and_out(self):
        self.confirmed((("TEA", 4),))
        text = self.run_ok("report", "movements", *MARCH)
        self.assertIn("TEA  in 0  out 4", text)

    def test_returns_by_reason(self):
        order = self.confirmed((("TEA", 4),))
        self.run_ok("return", order, "1", "1", "--date", "2026-03-05", "--reason", "damaged")
        self.run_ok("return", order, "1", "2", "--date", "2026-03-06")
        text = self.run_ok("report", "returns", *MARCH)
        self.assertIn("TEA  damaged  1", text)
        self.assertIn("TEA  no reason  2", text)

    def test_price_changes_of_a_period(self):
        self.run_ok("product", "price", "MUG", "3.50", "--date", "2026-03-10")
        text = self.run_ok("report", "price-changes", *MARCH)
        self.assertIn("2026-03-10  MUG  EUR 3.20 -> EUR 3.50", text)
        self.assertNotIn("TEA", text)

    def test_categories_with_stock(self):
        self.confirmed((("TEA", 4),))
        text = self.run_ok("report", "categories")
        self.assertIn("Drinks  products 1  on hand -4", text)
        self.assertIn("(none)  products 1  on hand 0", text)

    def test_purchases_per_supplier_in_eur(self):
        supplier = self.run_ok("supplier", "add", "Tea Importers",
                               "--invoices-in", "USD").strip()
        self.run_ok("purchase", "add", supplier, "A-1", "--date", "2026-03-02",
                    "--line", "TEA:10:5.50")
        text = self.run_ok("report", "purchases", *MARCH)
        self.assertIn("Tea Importers  invoices 1  EUR 50.00", text)
        self.assertIn("Total EUR 50.00", text)

    def test_a_period_that_ends_early_is_refused(self):
        code, _, err = self.run_shop(
            "report", "units", "--from", "2026-03-02", "--to", "2026-03-01")
        self.assertEqual(code, 2)
        self.assertIn("ends before", err)

    def test_api_unit_rows(self):
        self.confirmed((("MUG", 2),))
        conn = api.connect(self.db)
        self.addCleanup(conn.close)
        self.assertEqual(api.unit_rows(conn, "2026-03-01", "2026-03-31"),
                         [{"sku": "MUG", "sold": 2, "returned": 0}])
