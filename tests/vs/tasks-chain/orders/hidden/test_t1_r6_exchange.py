"""docs/data.md: every stored field is in the JSON export and import and in the CSV export."""
from _support import ShopCase, json

EMPTY = ("categories", "suppliers", "price_history", "addresses", "order_notes", "audit", "payments",
         "returns", "return_lines", "purchase_invoices", "purchase_lines", "receipts", "stock_movements",
         "stock_counts", "stock_count_lines")

# an export of the version before: orders without currency and rate
OLD_EXPORT = {
    "format": 1,
    "products": [{"id": 1, "sku": "C", "name": "Crate", "price_cents": 2000, "category_id": None}],
    "customers": [{"id": 1, "name": "Old Customer"}],
    "orders": [{"id": 1, "customer_id": 1, "address_id": None, "status": "draft", "date": "2026-01-05",
                "confirm_date": None, "due_date": None, "copied_from": None}],
    "order_lines": [{"id": 1, "order_id": 1, "line_no": 1, "product_id": 1, "description": "Crate",
                     "qty": 1, "unit_cents": 2000, "discount_bp": 0, "vat_bp": 2100}],
}


class ExchangeTest(ShopCase):

    def test_t1_a_R6_json_export_and_import_keep_currency(self):
        order = self.sold("USD")
        self.ok("export", "json", self.path("all.json"))
        with open(self.path("all.json"), encoding="utf-8") as handle:
            record = json.load(handle)["orders"][0]
        self.assertEqual((record["currency"], record["fx_ppm"]), ("USD", 1100000))
        other = self.path("other.db")
        self.ok("init", db=other)
        self.ok("import", "json", self.path("all.json"), db=other)
        self.assertIn("USD 26.62", self.show(order, db=other))

    def test_t1_a_R6_old_export_file_imports_as_eur(self):
        self.configure()
        self.ok("init")
        self.write(self.path("old.json"), json.dumps(dict({name: [] for name in EMPTY}, **OLD_EXPORT)))
        self.ok("import", "json", self.path("old.json"))
        self.assertIn("EUR 24.20", self.show(1))
        row = self.orders_csv()["1"]
        self.assertEqual((row["currency"], row["fx_ppm"]), ("EUR", "1000000"))

    def test_t1_a_R6_csv_orders_have_currency_and_rate(self):
        dollar = self.draft("USD")
        euro = self.draft()
        rows = self.orders_csv()
        self.assertEqual((rows[dollar]["currency"], rows[dollar]["fx_ppm"]), ("USD", "1100000"))
        self.assertEqual((rows[euro]["currency"], rows[euro]["fx_ppm"]), ("EUR", "1000000"))

    def test_t1_f_copy_keeps_currency(self):
        order = self.sold("USD")
        copy = self.ok("order", "copy", order, "--date", "2026-03-09").strip()
        self.assertIn("USD 22.00", self.show(copy))
