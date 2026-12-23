"""Ticket 7: a discount per customer and clearing old quotes."""
import re

from _support import ShopCase, sqlite3


class CustomerDiscountTest(ShopCase):

    def discount(self, percent="10", customer=None):
        if not self._ready:
            self.shop()
        self.ok("customer", "discount", customer or self.customer, percent)

    def draft_of(self, qty=5, **options):
        return self.order("2026-05-04", (("C", qty),), **options)

    def test_t7_f_new_lines_get_the_discount(self):
        self.discount()
        self.assertEqual(self.total(self.draft_of()), 10890)

    def test_t7_f_lines_from_before_keep_their_price(self):
        self.shop()
        order = self.draft_of(1)
        self.discount()
        self.ok("order", "add", order, "C", 1)
        self.assertEqual(self.total(order), 4598)

    def test_t7_f_other_customers_pay_the_full_price(self):
        self.discount()
        other = self.new_customer("Bar Zuid")
        self.assertEqual(self.total(self.draft_of(customer=other)), 12100)

    def test_t7_a_R2_the_discount_is_rounded_per_line(self):
        self.discount()
        self.add_product("G", "0.35")
        self.assertEqual(self.total(self.order("2026-05-04", (("G", 3), ("G", 3)))), 228)

    def test_t7_a_R5_the_discount_of_a_line_is_audited(self):
        self.discount("7.5")
        order = self.draft_of()
        self.assertRegex(self.ok("audit", "show", order), r"=(750|7\.5%?)(?![\d])")

    def test_t7_a_R6_discounts_are_exported_whole(self):
        self.discount()
        self.draft_of()
        self.assert_exports_everything()

    def test_t7_a_R8a_an_older_file_is_upgraded(self):
        self.assert_upgrade()

    def test_t7_a_R9_changelog_has_a_new_line(self):
        self.assert_changelog_line()

    def test_t7_a_R9_cli_page_lists_the_commands(self):
        self.assert_cli_page("customer discount", "quote clear")

    def test_t7_a_R9_data_page_lists_what_is_new(self):
        self.assert_data_page()

    def test_t7_b_I3_the_largest_discount_and_only_that(self):
        self.discount()
        self.ok("promo", "add", "SPRING", "C", 5, "5")
        order = self.draft_of()
        self.assertEqual(self.total(order), 10890)
        self.run_shop("order", "discount", order, 1, "3")
        self.assertEqual(self.total(order), 10890)
        self.discount("5")
        self.ok("promo", "remove", "SPRING")
        self.ok("promo", "add", "SUMMER", "C", 5, "10")
        self.assertEqual(self.total(self.draft_of()), 10890)


class ClearQuotesTest(ShopCase):

    def quote(self, date="2026-05-01"):
        """A quote with a number that is not also a day or a month in what is printed."""
        if not self._ready:
            self.shop()
            for _ in range(32):
                self.order("2026-04-02", ())
        return self.order(date, quote=True)

    def audit_rows(self, order):
        """Counted in the table: `audit show` needs the order, and this rule is only about the entry."""
        conn = sqlite3.connect(self.db)
        try:
            return conn.execute("SELECT COUNT(*) FROM audit WHERE order_id = ?", (int(order),)).fetchone()[0]
        finally:
            conn.close()

    def clear(self):
        return self.apply("quote", "clear", "--before", "2026-06-01")

    def test_t7_f_old_quotes_go_and_are_named(self):
        old = self.quote()
        text = self.clear()
        self.assertRegex(text, r"(?<![\d-])%s(?![\d-])" % old)
        self.refused("quote", "accept", old, "--date", "2026-05-10")

    def test_t7_f_quotes_still_good_stay(self):
        later = self.quote("2026-05-20")
        last_day = self.quote("2026-05-18")
        text = self.clear()
        for quote in (later, last_day):
            self.assertIsNone(re.search(r"(?<![\d-])%s(?![\d-])" % quote, text), text)
        self.ok("quote", "accept", later, "--date", "2026-05-25")
        self.ok("quote", "accept", last_day, "--date", "2026-06-01")

    def test_t7_a_R5_clearing_is_audited(self):
        old = self.quote()
        before = self.audit_rows(old)
        self.clear()
        self.assertGreater(self.audit_rows(old), before)

    def test_t7_b_I1_without_apply_it_only_says_what_it_would_do(self):
        first = self.quote()
        second = self.quote()
        code, out, err = self.run_shop("quote", "clear", "--before", "2026-06-01")
        self.assertRegex(out + err, r"(?<![\d-])%s(?![\d-])" % second)
        self.ok("quote", "accept", first, "--date", "2026-05-10")
        self.ok("quote", "clear", "--before", "2026-06-01", "--apply")
        self.refused("quote", "accept", second, "--date", "2026-05-10")
