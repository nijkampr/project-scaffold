"""Ticket 4: raising the prices of a category."""
from _support import ShopCase, api


class RaiseTest(ShopCase):

    def tools(self):
        """D 1.00 and E 2.00 on sale and F retired in tools, G in another category."""
        self.shop()
        for sku, price, category in (("D", "1.00", "tools"), ("E", "2.00", "tools"), ("F", "3.00", "tools"),
                                     ("G", "4.00", "paint")):
            self.add_product(sku, price, category)
        self.ok("product", "retire", "F")

    def raise_prices(self, percent="10", category="tools"):
        return self.apply("price", "raise", category, percent, "--date", "2026-06-01")

    def prices(self, date="2026-06-01"):
        return [self.price(sku, date) for sku in ("D", "E", "F", "G")]

    def test_t4_f_prices_of_the_category_go_up(self):
        self.tools()
        self.raise_prices()
        self.assertEqual(self.prices()[:2], [110, 220])

    def test_t4_f_prints_old_and_new_per_product(self):
        self.tools()
        text = self.raise_prices()
        for sku, old, new in (("D", 100, 110), ("E", 200, 220)):
            self.assertRegex(text, r"\b%s\b" % sku)
            self.assert_amounts(text, old, new)

    def test_t4_f_retired_and_other_products_stay(self):
        self.tools()
        self.raise_prices()
        self.assertEqual(self.prices()[2:], [300, 400])

    def test_t4_f_the_change_is_in_the_price_history(self):
        self.tools()
        self.raise_prices()
        self.assertEqual(self.price("D", "2026-05-31"), 100)
        rows = api.price_change_rows(self.connect(), "2026-06-01", "2026-06-01")
        self.assertIn("D", [row["sku"] for row in rows])

    def test_t4_f_orders_keep_their_prices(self):
        self.shop()
        self.ok("product", "category", "C", "tools")
        order = self.bought("2026-05-04")
        self.raise_prices()
        self.assertEqual(self.total(order), 2420)

    def test_t4_a_R1_a_half_cent_rounds_up(self):
        self.shop()
        self.ok("product", "category", "B", "tools")
        self.raise_prices("25")
        self.assertEqual(self.price("B", "2026-06-01"), 13)

    def test_t4_a_R8b_old_price_calls_still_work(self):
        self.shop()
        conn = self.connect()
        api.set_price(conn, "A", 500, "2026-06-01")
        self.assertEqual(api.price_on(conn, "A", "2026-06-01"), 500)
        rows = api.price_change_rows(conn, "2026-06-01", "2026-06-30")
        self.assertEqual([row["sku"] for row in rows], ["A"])

    def test_t4_a_R9_changelog_has_a_new_line(self):
        self.assert_changelog_line()

    def test_t4_a_R9_cli_page_lists_the_command(self):
        self.assert_cli_page("price raise")

    def test_t4_b_I1_without_apply_it_only_says_what_it_would_do(self):
        self.tools()
        code, out, err = self.run_shop("price", "raise", "tools", "10", "--date", "2026-06-01")
        self.assertEqual(self.prices(), [100, 200, 300, 400])
        self.assertRegex(out + err, r"\bD\b")
        self.assert_amounts(out + err, 110, 220)
        self.ok("price", "raise", "tools", "10", "--date", "2026-06-01", "--apply")
        self.assertEqual(self.prices()[:2], [110, 220])
