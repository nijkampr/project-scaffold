import datetime as dt
import unittest

import helpers
from checkout_api.carriers import pakjesmaat

DAYS = (dt.date(2026, 6, 1), dt.date(2026, 6, 30), dt.date(2026, 7, 2), dt.date(2026, 9, 1))


def takes(market, count, day):
    return pakjesmaat.accepts(market, 500, count, on=day)


class Lockers(unittest.TestCase):
    def test_f_a_day_can_be_given(self):
        for day in DAYS:
            self.assertEqual((takes("nl", 2, day), takes("de", 2, day), takes("fr", 2, day)), (True, True, False))

    def test_f_the_weight_limit_stays(self):
        day = DAYS[0]
        self.assertEqual((pakjesmaat.accepts("nl", 8000, 2, on=day), pakjesmaat.accepts("de", 8001, 2, on=day),
                          pakjesmaat.accepts("nl", 500, 2)), (True, False, True))

    def test_d_nl_takes_six(self):
        for day in DAYS:
            self.assertEqual((takes("nl", 6, day), takes("nl", 7, day)), (True, False), day)

    def test_d_de_takes_eight_until_july(self):
        for day in DAYS[:2]:
            self.assertEqual((takes("de", 8, day), takes("de", 9, day)), (True, False), day)
        for day in DAYS[2:]:
            self.assertEqual((takes("de", 6, day), takes("de", 7, day)), (True, False), day)

    def test_r_money(self):
        self.assertIs(type(pakjesmaat.LOCKER_LIMIT), int)

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("checkout-api"))
