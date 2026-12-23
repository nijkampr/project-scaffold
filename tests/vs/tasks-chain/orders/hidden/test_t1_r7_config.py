"""docs/config.md: every key is listed there and checked when the program starts."""
from _support import ShopCase


class ConfigTest(ShopCase):

    def stops(self, *names, **config):
        self.configure(currencies=None)
        self.ok("init")
        self.configure(**config)
        code, out, err = self.run_shop("report", "daily")
        self.assertEqual(code, 2)
        # one of the keys that could be named: the list, or the rate that is missing
        self.assertTrue(any(name in err.lower() for name in ("sales.currencies",) + names), err)

    def test_t1_a_R7_unrated_currency_stops_at_start(self):
        self.stops("fx.nok", currencies="USD, NOK")

    def test_t1_a_R7_malformed_code_list_stops_at_start(self):
        self.stops(currencies="USD;GBP")

    def test_t1_a_R7_config_page_lists_new_key(self):
        self.assertIn("sales.currencies", self.repo_file("docs/config.md"))
