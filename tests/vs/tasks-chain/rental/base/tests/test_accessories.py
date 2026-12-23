from helpers import ShopCase


class AccessoryTest(ShopCase):
    def lend(self, count="2"):
        self.ok("accessory", "add", "bit8", "Masonry bit 8 mm", "--group", "drills", "--owned", "3")
        rental = self.rent()
        self.ok("accessory", "lend", rental, "BIT8", "--count", count)
        return rental

    def test_no_more_than_the_shelf_holds(self):
        rental = self.lend()
        self.assertEqual(self.run_shop("accessory", "lend", rental, "BIT8", "--count", "2")[0], 1)

    def test_what_stays_away_is_missing_until_it_is_back(self):
        rental = self.lend()
        self.ok("rental", "return", rental, "--date", "2026-05-06")
        self.assertIn("BIT8", self.ok("accessory", "missing"))
        self.ok("accessory", "back", rental, "BIT8")
        self.ok("accessory", "lost", rental, "BIT8")
        self.assertIn("nothing is missing", self.ok("accessory", "missing"))
        self.assertRegex(self.ok("accessory", "list"), r"BIT8.*\b2\b")
