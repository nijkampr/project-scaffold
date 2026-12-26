import json
import os
import unittest
from unittest import mock

import helpers
from checkout_api import config, provider

SMALL = {"provider.max_attempts": 2, "provider.night_attempts": 1}
BY_DAY = range(6, 24)
AT_NIGHT = range(0, 6)


def prod(**extra):
    return dict(config.load(environment="prod"), **extra)


class NightRetry(unittest.TestCase):
    def test_f_by_day_as_before(self):
        self.assertEqual([provider.attempts_for(SMALL, hour) for hour in BY_DAY], [2] * 18)

    def test_f_more_at_night(self):
        self.assertEqual([provider.attempts_for(SMALL, hour) for hour in AT_NIGHT], [3] * 6)

    def test_f_no_extra_when_set_to_none(self):
        none = dict(SMALL, **{"provider.night_attempts": 0})
        self.assertEqual((provider.attempts_for(none, 0), provider.attempts_for(none, 12)), (2, 2))

    def test_f_prod_tries_more_at_night(self):
        settings = prod()
        day = provider.attempts_for(settings, 12)
        self.assertEqual(day, settings["provider.max_attempts"])
        self.assertGreater(provider.attempts_for(settings, 3), day)

    def test_f_authorise_goes_by_it(self):
        made = []

        def slow(payment, **how):
            made.append(payment)
            raise TimeoutError

        for tries in (1, 2):
            made.clear()
            with mock.patch.object(provider, "attempts_for", lambda *a, **k: tries):
                with self.assertRaises(provider.Unreachable):
                    provider.authorise(slow, "pay_1", "J-77", prod(), sleep=lambda seconds: None)
            self.assertEqual(len(made), tries)

    def test_f_authorise_by_the_hour_in_utc(self):
        made = []

        def slow(payment, **how):
            made.append(payment)
            raise TimeoutError

        settings = prod(**{"provider.max_attempts": 3, "provider.night_attempts": 1})
        # ten hours ahead of UTC, so that the local hour is by day when the UTC hour is at night, and the other way round
        for moment, tries in (("2026-08-07T02:00:00", 4), ("2026-08-07T14:00:00", 3)):
            made.clear()
            with helpers.clock(moment, "EAST-10"), self.assertRaises(provider.Unreachable):
                provider.authorise(slow, "pay_1", "J-77", settings, sleep=lambda seconds: None)
            self.assertEqual(len(made), tries, moment)

    def test_d_never_more_than_four(self):
        for settings in (prod(), prod(**{"provider.night_attempts": 10})):
            self.assertLessEqual(max(provider.attempts_for(settings, hour) for hour in range(24)), 4)

    def test_r_settings(self):
        base = json.loads(helpers.read("checkout-api", "config/base.json"))
        self.assertIn("provider.night_attempts", base)
        folder = os.path.join(helpers.repo("checkout-api"), "config", "env")
        for name in os.listdir(folder):
            self.assertLessEqual(set(json.loads(helpers.read("checkout-api", "config/env/" + name))), set(base), name)

    def test_r_logline(self):
        def slow(payment, **how):
            raise TimeoutError

        listener = helpers.Heard("provider")
        self.addCleanup(listener.close)
        with self.assertRaises(provider.Unreachable):
            provider.authorise(slow, "pay_1", "J-77", prod())
        said = [record.getMessage() for record in listener.records]
        self.assertTrue(said)
        self.assertEqual([x for x in said if "job=J-77" not in x], [])

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("checkout-api"))
