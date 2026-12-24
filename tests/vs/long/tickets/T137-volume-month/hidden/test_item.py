import unittest

import helpers
from settlement_worker import fees


class VolumeMonth(unittest.TestCase):
    def test_f_the_month_before(self):
        history = {"2026-04": 100, "2026-05": 6000000, "2026-06": 7}
        self.assertEqual(fees.rate_volume(history, "2026-06"), 6000000)

    def test_f_january_looks_at_december(self):
        history = {"2025-12": 5, "2026-01": 9, "2026-12": 11}
        self.assertEqual(fees.rate_volume(history, "2026-01"), 5)

    def test_f_nothing_for_that_month(self):
        self.assertEqual((fees.rate_volume({"2026-06": 7, "2026-04": 3}, "2026-06"),
                          fees.rate_volume({}, "2026-06")), (0, 0))

    def test_r_money(self):
        big = 2 ** 53 + 1
        found = fees.rate_volume({"2026-09": big}, "2026-10")
        self.assertEqual((type(found), found), (int, big))
        self.assertIs(type(fees.with_volume_rate(105, found)), int)

    def test_r_fee_down(self):
        rate = lambda volume: fees.rate_volume({"2026-05": volume}, "2026-06")
        self.assertEqual((fees.with_volume_rate(105, rate(1000000)), fees.with_volume_rate(7, rate(5000000))), (94, 5))

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("settlement-worker"))
