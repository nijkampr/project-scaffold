import unittest

import helpers
from settlement_worker import fees


class ContractFee(unittest.TestCase):
    def test_f_new_contracts_round_half_up(self):
        # card: 10 plus 1.4% of the amount, here 10.5, 13.986 and 17.5 before rounding
        self.assertEqual([fees.for_contract("card", a, "2026-07-15") for a in (750, 999, 1250)], [21, 24, 28])

    def test_f_the_first_of_june_is_new(self):
        self.assertEqual(fees.for_contract("card", 750, "2026-06-01"), 21)

    def test_f_below_the_half_stays_down(self):
        self.assertEqual((fees.for_contract("card", 100, "2026-06-01"), fees.for_contract("instant", 750, "2026-06-01")),
                         (11, 29))

    def test_r_fee_down(self):
        self.assertEqual([fees.for_contract("card", 750, day) for day in ("2025-01-10", "2026-05-31", None)],
                         [20, 20, 20])
        self.assertEqual((fees.fee_for("card", 999), fees.fee_for("card", 750)), (23, 20))

    def test_r_money(self):
        for day in ("2026-05-31", "2026-06-01", None):
            self.assertIs(type(fees.for_contract("wallet", 1234567, day)), int)

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("settlement-worker"))
