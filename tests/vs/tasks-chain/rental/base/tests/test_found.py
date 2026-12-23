from helpers import ShopCase


class FoundTest(ShopCase):
    def item(self):
        return self.ok("found", "add", self.rent(), "a pair of gloves", "--date", "2026-05-04").strip()

    def test_kept_for_ninety_days(self):
        number = self.item()
        self.assertIn("2026-08-02", self.ok("found", "list"))
        args = ("found", "settle", number, "thrown_away", "--date")
        self.assertEqual(self.run_shop(*args, "2026-08-01")[0], 1)
        self.ok(*args, "2026-08-02")
        self.assertIn("nothing kept", self.ok("found", "list"))

    def test_collected_at_any_time(self):
        number = self.item()
        self.ok("found", "settle", number, "collected", "--date", "2026-05-05")
        self.assertEqual(self.run_shop("found", "settle", number, "collected", "--date", "2026-05-06")[0], 1)
