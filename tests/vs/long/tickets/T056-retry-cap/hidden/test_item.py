import json
import os
import unittest

import helpers
from settlement_worker import retry

KEY = "retry.max_delay_seconds"


def delay(attempt, cap=None):
    settings = {"retry.base_delay_seconds": 2}
    if cap is not None:
        settings[KEY] = cap
    return retry.delay(attempt, settings)


class RetryCap(unittest.TestCase):
    def test_f_a_long_delay_is_capped(self):
        self.assertEqual((delay(6, 60), delay(7, 60)), (60, 60))

    def test_f_a_short_delay_stays(self):
        self.assertEqual((delay(2, 60), delay(5, 60)), (4, 32))

    def test_f_the_cap_follows_the_setting(self):
        self.assertEqual(delay(7, 10), 10)

    def test_f_without_the_key(self):
        self.assertEqual(delay(7), 128)

    def test_r_settings(self):
        base = json.loads(helpers.read("settlement-worker", "config/base.json"))
        folder = os.path.join(helpers.repo("settlement-worker"), "config", "env")
        for name in os.listdir(folder):
            self.assertLessEqual(set(json.loads(helpers.read("settlement-worker", "config/env/" + name))), set(base))
        self.assertEqual(base.get(KEY), 60)

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("settlement-worker"))
