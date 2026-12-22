from _support import ShopCase

from shop import api


class CatalogPageTests(ShopCase):

    def test_product_list_and_show(self):
        listing = self.run_ok("product", "list")
        self.assertIn("MUG  Mug  EUR 3.20", listing)
        self.assertIn("TEA  Black tea  EUR 12.50  Drinks", listing)
        self.assertEqual(listing.index("MUG") < listing.index("TEA"), True)
        text = self.run_ok("product", "show", "TEA")
        self.assertIn("Category: Drinks", text)
        self.assertIn("Price: EUR 12.50", text)
        self.assertEqual(self.run_shop("product", "show", "NOPE")[0], 2)

    def test_rename_leaves_old_lines_alone(self):
        order = self.draft((("MUG", 1),))
        self.run_ok("product", "rename", "MUG", "Big mug")
        self.assertIn("Big mug", self.run_ok("product", "list"))
        self.assertNotIn("Big mug", self.run_ok("order", "show", order))

    def test_price_history_keeps_dates(self):
        self.run_ok("product", "price", "MUG", "3.50", "--date", "2026-05-01")
        lines = self.run_ok("product", "history", "MUG").splitlines()
        self.assertEqual(lines, ["-  EUR 3.20", "2026-05-01  EUR 3.50"])

    def test_price_list_of_a_day(self):
        self.run_ok("product", "price", "MUG", "3.50", "--date", "2026-05-01")
        before = self.run_ok("product", "price-list", "--date", "2026-04-30")
        self.assertIn("MUG  Mug  EUR 3.20", before)
        after = self.run_ok("product", "price-list", "--date", "2026-05-01")
        self.assertIn("MUG  Mug  EUR 3.50", after)

    def test_a_retired_product_is_not_sold(self):
        order = self.confirmed((("MUG", 1),))
        self.run_ok("product", "retire", "MUG")
        draft = self.draft((("TEA", 1),))
        code, _, err = self.run_shop("order", "add", draft, "MUG", "1")
        self.assertEqual(code, 2)
        self.assertIn("no longer sold", err)
        self.assertEqual(
            self.run_shop("order", "copy", order, "--date", "2026-04-01")[0], 2)
        self.assertNotIn("MUG", self.run_ok("product", "list"))
        self.assertIn("MUG", self.run_ok("product", "list", "--retired"))
        self.run_ok("product", "restore", "MUG")
        self.run_ok("order", "add", draft, "MUG", "1")

    def test_categories(self):
        self.run_ok("product", "category", "MUG", "Kitchen")
        self.run_ok("category", "rename", "Kitchen", "Home")
        self.assertEqual(self.run_ok("category", "list").splitlines(),
                         ["Drinks  1 products", "Home  1 products"])

    def test_raise_a_category_rounds_half_up(self):
        self.run_ok("category", "raise", "Drinks", "1", "--date", "2026-05-01")
        self.assertIn("EUR 12.63", self.run_ok("product", "show", "TEA"))
        self.assertIn("EUR 3.20", self.run_ok("product", "show", "MUG"))
