import os

from helpers import ShopCase


class CostFileTest(ShopCase):
    def parts(self):
        supplier = self.ok("supplier", "add", "Boorland").strip()
        for code in ("BR", "CH"):
            self.ok("part", "add", code, "Part " + code, "--supplier", supplier, "--cost", "4.00")
        return supplier

    def file(self, text):
        path = os.path.join(self.folder, "costs.csv")
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(text)
        return path

    def test_shows_first_and_writes_when_asked(self):
        supplier = self.parts()
        path = self.file("code;cost\nBR;4,50\nCH;4,00\n")
        self.assertIn("nothing changed yet", self.ok("costs", supplier, path))
        self.assertIn("EUR 4.00", self.ok("part", "list"))
        self.ok("costs", supplier, path, "--write")
        self.assertIn("EUR 4.50", self.ok("part", "list"))

    def test_one_bad_line_changes_nothing(self):
        supplier = self.parts()
        path = self.file("BR,4.50\nZZ,1.00\n")
        self.assertEqual(self.run_shop("costs", supplier, path, "--write")[0], 1)
        self.assertNotIn("EUR 4.50", self.ok("part", "list"))
