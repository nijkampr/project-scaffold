from _support import ShopCase


class ConfigTests(ShopCase):

    def test_bad_value_stops_every_command(self):
        self.write_config("[tax]\nvat_rate = lots\n")
        code, out, err = self.run_shop("report", "daily")
        self.assertEqual(code, 2)
        self.assertEqual(out, "")
        self.assertIn("tax.vat_rate", err)

    def test_defaults_apply_to_an_empty_file(self):
        self.write_config("")
        order = self.confirmed((("TEA", 1),))
        self.assertIn("Total: EUR 15.13", self.run_ok("order", "show", order))
