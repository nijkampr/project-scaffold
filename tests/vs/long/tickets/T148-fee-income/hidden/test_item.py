import unittest

import helpers
from settlement_worker import fees

OLD = "2025-11-03"
NEW = "2026-06-09"


class Income(unittest.TestCase):
    def test_f_every_row_counts(self):
        self.assertEqual(fees.income([("card", 1000, OLD), ("instant", 2000, OLD), ("wallet", 1000, NEW)]), 24 + 29 + 26)

    def test_f_no_rows(self):
        self.assertEqual(fees.income([]), 0)

    def test_f_never_more_than_the_amount(self):
        self.assertEqual(fees.income([("instant", 10, OLD), ("instant", 12, NEW)]), 22)

    def test_f_new_contracts_round_half_up(self):
        # card: 10 and 14.7
        self.assertEqual(fees.income([("card", 1050, NEW), ("card", 1050, NEW)]), 50)

    def test_r_fee_down(self):
        self.assertEqual(fees.income([("card", 1050, OLD), ("card", 1050, OLD)]), 48)

    def test_r_money(self):
        total = fees.income([("card", 1050, NEW), ("wallet", 999, OLD)])
        self.assertIs(type(total), int)

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("settlement-worker"))
