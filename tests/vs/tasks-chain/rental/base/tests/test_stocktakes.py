from helpers import ShopCase


class StocktakeTest(ShopCase):
    def start(self):
        self.ok("tool", "add", "D2", "Small drill", "--group", "drills", "--day", "8.00", "--week", "32.00",
                "--value", "90.00")
        self.ok("stocktake", "start", "--date", "2026-05-04", "--by", "Koen")

    def test_what_was_not_scanned_is_missing_unless_it_is_out(self):
        self.start()
        self.rent()
        text = self.ok("stocktake", "finish", "--date", "2026-05-04")
        self.assertIn("missing: 1", text)
        self.assertIn("D2", text)
        self.assertNotIn("D1", text)

    def test_a_tool_booked_as_out_that_is_on_the_shelf_shows(self):
        self.start()
        self.rent()
        self.ok("stocktake", "scan", "D1", "D2")
        self.assertIn("booked as out: 1", self.ok("stocktake", "status"))

    def test_one_at_a_time_and_no_double_scan(self):
        self.start()
        self.assertEqual(self.run_shop("stocktake", "start", "--date", "2026-05-04", "--by", "An")[0], 1)
        self.ok("stocktake", "scan", "D1")
        self.assertEqual(self.run_shop("stocktake", "scan", "D1")[0], 1)
