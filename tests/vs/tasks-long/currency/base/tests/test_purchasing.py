import csv

from _support import ShopCase

from shop import api


class PurchasingTests(ShopCase):

    def test_foreign_invoice_in_the_ledger(self):
        conn = api.connect(self.db)
        self.addCleanup(conn.close)
        cfg = api.load_config(self.config)
        supplier = api.add_supplier(conn, "Tea Importers", "USD")
        invoice = api.record_purchase(conn, cfg, supplier, "A-17", "2026-03-01",
                                      [("TEA", 10, 550), ("MUG", 3, 100)])
        api.receive_purchase(conn, invoice, "2026-03-02")
        api.export_ledger(conn, self.path("ledger.csv"))
        with open(self.path("ledger.csv"), newline="", encoding="utf-8") as handle:
            rows = list(csv.DictReader(handle))
        self.assertEqual(rows[0]["account"], "purchases")
        self.assertEqual(rows[0]["amount"], "5273")
        self.assertEqual(rows[0]["orig_currency"], "USD")
        self.assertEqual(rows[0]["orig_amount"], "5800")
        self.assertEqual(api.verify_books(conn), [])
