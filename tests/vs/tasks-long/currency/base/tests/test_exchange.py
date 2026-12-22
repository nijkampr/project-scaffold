import csv

from _support import ShopCase


class ExchangeTests(ShopCase):

    def test_json_round_trip(self):
        order = self.confirmed((("TEA", 4),))
        shown = self.run_ok("order", "show", order)
        self.run_ok("export", "json", self.path("all.json"))
        self.db = self.path("copy.db")
        self.run_ok("init")
        self.run_ok("import", "json", self.path("all.json"))
        self.assertEqual(self.run_ok("order", "show", order), shown)
        self.assertIn("2026-03-03", self.run_ok("report", "daily"))

    def test_csv_files(self):
        self.confirmed((("TEA", 4),))
        self.run_ok("export", "csv", self.path("out"))
        with open(self.path("out/order_lines.csv"), newline="", encoding="utf-8") as handle:
            rows = list(csv.DictReader(handle))
        self.assertEqual(rows[0]["unit_cents"], "1250")
        self.assertEqual(rows[1]["kind"], "shipping")

    def test_ledger_rows_add_up_to_zero(self):
        order = self.confirmed((("TEA", 4),))
        self.run_ok("pay", order, "10.00", "--date", "2026-03-04")
        self.run_ok("export", "ledger", self.path("ledger.csv"))
        with open(self.path("ledger.csv"), newline="", encoding="utf-8") as handle:
            rows = list(csv.DictReader(handle))
        self.assertEqual(sum(int(row["amount"]) for row in rows), 0)
        self.assertEqual(rows[0]["account"], "receivable")
        self.assertEqual(rows[0]["amount"], "6655")
