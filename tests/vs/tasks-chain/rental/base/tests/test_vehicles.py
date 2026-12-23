from helpers import ShopCase


class VehicleTest(ShopCase):
    def van(self):
        self.ok("vehicle", "add", "ab-12-cd", "Van", "--inspection", "2026-05-20")

    def test_odometer_only_goes_up(self):
        self.van()
        self.ok("vehicle", "trip", "AB-12-CD", "1000", "--date", "2026-05-04", "--purpose", "run")
        self.assertIn("50 km", self.ok("vehicle", "trip", "AB-12-CD", "1050", "--date", "2026-05-05", "--purpose", "run"))
        code, _, err = self.run_shop("vehicle", "trip", "AB-12-CD", "1050", "--date", "2026-05-06", "--purpose", "run")
        self.assertEqual(code, 1)
        self.assertIn("1050", err)

    def test_year_figures_and_what_is_due(self):
        self.van()
        self.ok("vehicle", "trip", "AB-12-CD", "1000", "--date", "2026-05-04", "--purpose", "run")
        self.ok("vehicle", "trip", "AB-12-CD", "1200", "--date", "2026-06-04", "--purpose", "run")
        self.ok("vehicle", "fuel", "AB-12-CD", "40.5", "80.00", "--date", "2026-06-04")
        self.assertIn("200 km, 40.5 l, EUR 80.00", self.ok("vehicle", "year", "2026"))
        self.assertIn("2026-05-20", self.ok("vehicle", "due", "--date", "2026-05-04"))
        self.ok("vehicle", "sell", "AB-12-CD")
        self.assertIn("no inspection", self.ok("vehicle", "due", "--date", "2026-05-04"))
