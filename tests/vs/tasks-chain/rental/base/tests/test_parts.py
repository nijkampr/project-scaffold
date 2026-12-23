import unittest

from helpers import ShopCase
from toolhire.rules import stock


class StockRuleTest(unittest.TestCase):
    def test_low_at_the_level_and_below(self):
        self.assertTrue(stock.is_low(2, 2))
        self.assertFalse(stock.is_low(3, 2))

    def test_a_level_of_none_is_never_low(self):
        self.assertFalse(stock.is_low(0, 0))

    def test_whole_order_sizes_until_above_the_level(self):
        self.assertEqual(stock.to_order(1, 4, 10, 0), 10)
        self.assertEqual(stock.to_order(0, 12, 5, 0), 15)

    def test_what_is_on_the_way_counts(self):
        self.assertEqual(stock.to_order(1, 4, 10, 10), 0)


class PartTest(ShopCase):
    def part(self):
        supplier = self.ok("supplier", "add", "Boorland", "--town", "Gouda").strip()
        self.ok("part", "add", "ch13", "Chuck 13 mm", "--supplier", supplier, "--cost", "8.50", "--reorder", "2",
                "--size", "5")
        return supplier

    def test_on_hand_is_the_sum_of_the_movements(self):
        self.part()
        self.ok("part", "in", "CH13", "6", "--date", "2026-05-04")
        self.assertIn("on hand: 4", self.ok("part", "out", "CH13", "2", "--date", "2026-05-05"))
        self.assertIn("EUR 34.00", self.ok("part", "list"))

    def test_the_shelf_cannot_go_below_nothing(self):
        self.part()
        code, _, err = self.run_shop("part", "out", "CH13", "1", "--date", "2026-05-05")
        self.assertEqual(code, 1)
        self.assertIn("only 0", err)

    def test_a_count_books_the_difference(self):
        self.part()
        self.ok("part", "in", "CH13", "6", "--date", "2026-05-04")
        self.assertIn("difference: -1", self.ok("part", "count", "CH13", "5", "--date", "2026-05-06"))
        self.assertIn("count", self.ok("part", "history", "CH13"))

    def test_what_is_short_is_listed_to_order(self):
        self.part()
        self.assertIn("CH13", self.ok("part", "reorder"))
        self.ok("part", "in", "CH13", "3", "--date", "2026-05-04")
        self.assertIn("nothing to order", self.ok("part", "reorder"))

    def test_a_dropped_supplier_stays_on_record(self):
        supplier = self.part()
        self.ok("supplier", "drop", supplier)
        self.assertNotIn("Boorland", self.ok("supplier", "list"))
        self.assertIn("Boorland", self.ok("supplier", "list", "--all"))
