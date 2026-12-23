import os
import unittest

from helpers import ShopCase
from toolhire.rules import cash


class CashRuleTest(unittest.TestCase):
    def test_money_out_counts_below_zero(self):
        self.assertEqual(cash.expected(1000, [("sale", 500), ("expense", 200), ("to_bank", 300)]), 1000)

    def test_pieces(self):
        self.assertEqual(cash.count_total(cash.parse_pieces(["5000x2", "50x3"])), 10150)


class TillTest(ShopCase):
    def add(self, kind, amount, day="2026-05-04", note="x"):
        return self.run_shop("till", "add", kind, amount, "--date", day, "--note", note)

    def test_close_and_carry_over(self):
        self.add("float", "100.00")
        self.add("sale", "20.00")
        self.assertIn("short by EUR 5.00", self.ok("till", "close", "--date", "2026-05-04", "--counted", "115.00"))
        self.assertIn("EUR 115.00", self.ok("till", "show", "--date", "2026-05-05"))

    def test_a_closed_day_takes_no_more_entries(self):
        self.ok("till", "close", "--date", "2026-05-04", "--counted", "0")
        self.assertEqual(self.add("sale", "1.00")[0], 1)

    def test_a_correction_needs_a_note(self):
        self.assertEqual(self.add("correction", "-1.00", note="")[0], 1)
        self.assertEqual(self.add("correction", "-1.00", note="typed twice")[0], 0)

    def test_export_of_the_closings(self):
        self.ok("till", "close", "--date", "2026-05-04", "--pieces", "500x1")
        path = os.path.join(self.folder, "till.csv")
        self.ok("till", "export", path, "--from", "2026-05-01", "--to", "2026-05-31")
        with open(path, encoding="utf-8") as handle:
            self.assertIn("2026-05-04,0,500,500", handle.read())
