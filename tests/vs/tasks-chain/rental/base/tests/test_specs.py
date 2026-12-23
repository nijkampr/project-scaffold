from helpers import ShopCase


class SheetTest(ShopCase):
    def test_sheet_with_weight_and_warning(self):
        self.ok("sheet", "set", "D1", "--weight-grams", "3400", "--noise-db", "95", "--power", "mains")
        number = self.ok("sheet", "warn", "D1", "Look for cables before drilling into a wall.").strip()
        text = self.ok("sheet", "show", "D1")
        self.assertIn("3.4 kg", text)
        self.assertIn("ear protection", text)
        self.assertIn("cables", text)
        self.ok("sheet", "unwarn", number)
        self.assertNotIn("cables", self.ok("sheet", "show", "D1"))

    def test_nothing_given_is_refused(self):
        self.assertEqual(self.run_shop("sheet", "set", "D1")[0], 1)
