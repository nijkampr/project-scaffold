import json
import os

from helpers import ShopCase


class DataTest(ShopCase):
    def test_export_and_import(self):
        self.rent()
        path = os.path.join(self.folder, "all.json")
        self.ok("export", "json", path)
        with open(path, encoding="utf-8") as handle:
            self.assertEqual(len(json.load(handle)["rentals"]), 1)
        self.db = os.path.join(self.folder, "other.db")
        self.ok("init")
        self.ok("import", "json", path)
        self.assertIn("D1", self.ok("rental", "open"))

    def test_revenue(self):
        self.ok("pay", self.rent(), "36.00", "--date", "2026-05-04")
        self.assertIn("EUR 36.00", self.ok("report", "revenue", "--from", "2026-05-01", "--to", "2026-05-31"))

    def test_every_change_is_in_the_trail(self):
        self.assertIn("customer 1 create", self.ok("audit", "list"))
