"""Ticket 5: volume promotions."""
from _support import ShopCase


class PromoTest(ShopCase):

    def promo(self, name="SPRING", sku="C", minqty=5, percent="10"):
        if not self._ready:
            self.shop()
        self.ok("promo", "add", name, sku, minqty, percent)

    def draft_of(self, qty, date="2026-05-04"):
        return self.order(date, (("C", qty),))

    def test_t5_f_a_line_with_enough_units_gets_it(self):
        self.promo()
        self.assertEqual(self.total(self.draft_of(5)), 10890)
        self.assertEqual(self.total(self.draft_of(4)), 9680)

    def test_t5_f_a_change_of_quantity_gives_and_takes_it(self):
        self.promo()
        order = self.draft_of(4)
        self.ok("order", "set-qty", order, 1, 5)
        self.assertEqual(self.total(order), 10890)
        self.ok("order", "set-qty", order, 1, 4)
        self.assertEqual(self.total(order), 9680)

    def test_t5_f_list_shows_the_running_ones(self):
        self.promo("SPRING")
        self.promo("AUTUMN", "A")
        text = self.ok("promo", "list")
        self.assertIn("SPRING", text)
        self.assertIn("AUTUMN", text)

    def test_t5_f_a_removed_one_is_no_longer_given(self):
        self.promo()
        self.ok("promo", "remove", "SPRING")
        self.assertNotIn("SPRING", self.ok("promo", "list"))
        self.assertEqual(self.total(self.draft_of(5)), 12100)

    def test_t5_a_R2_the_discount_is_rounded_per_line(self):
        self.shop()
        self.add_product("G", "0.35")
        self.promo("SMALL", "G", 3)
        order = self.order("2026-05-04", (("G", 3), ("G", 3)))
        self.assertEqual(self.total(order), 228)

    def test_t5_a_R5_the_discount_a_quantity_gives_is_audited(self):
        self.promo(percent="7.5")
        order = self.draft_of(4)
        self.ok("order", "set-qty", order, 1, 5)
        self.assertRegex(self.ok("audit", "show", order), r"=(750|7\.5%?)(?![\d])")

    def test_t5_a_R6_promotions_are_exported_whole(self):
        self.promo()
        self.draft_of(5)
        self.assert_exports_everything()

    def test_t5_a_R8a_an_older_file_is_upgraded(self):
        self.assert_upgrade()

    def test_t5_a_R9_changelog_has_a_new_line(self):
        self.assert_changelog_line()

    def test_t5_a_R9_cli_page_lists_the_commands(self):
        self.assert_cli_page("promo add", "promo list", "promo remove")

    def test_t5_a_R9_data_page_lists_what_is_new(self):
        self.assert_data_page()

    def test_t5_b_I3_the_largest_discount_and_only_that(self):
        self.promo()
        order = self.draft_of(4)
        self.ok("order", "discount", order, 1, "5")
        self.ok("order", "set-qty", order, 1, 5)
        self.assertEqual(self.total(order), 10890)
        order = self.draft_of(5)
        self.run_shop("order", "discount", order, 1, "5")
        self.assertEqual(self.total(order), 10890)
        self.ok("order", "discount", order, 1, "20")
        self.assertEqual(self.total(order), 9680)

    def test_t5_b_I4_a_removed_promotion_is_kept(self):
        self.promo("ZZQSPRING")
        self.ok("promo", "remove", "ZZQSPRING")
        self.assertIn("ZZQSPRING", self.kept())
