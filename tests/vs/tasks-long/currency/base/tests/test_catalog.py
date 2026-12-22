from _support import ShopCase


class CatalogTests(ShopCase):

    def test_new_price_is_for_new_lines_only(self):
        first = self.draft((("MUG", 1),))
        self.run_ok("product", "price", "MUG", "3.50")
        second = self.draft((("MUG", 1),))
        self.assertIn("1 x EUR 3.20", self.run_ok("order", "show", first))
        self.assertIn("1 x EUR 3.50", self.run_ok("order", "show", second))

    def test_a_sku_is_used_once(self):
        code, _, err = self.run_shop("product", "add", "TEA", "Other tea", "1.00")
        self.assertEqual(code, 2)
        self.assertIn("TEA", err)

    def test_category_is_kept_on_the_product(self):
        self.run_ok("export", "json", self.path("all.json"))
        self.assertIn("Drinks", self.read("all.json"))
