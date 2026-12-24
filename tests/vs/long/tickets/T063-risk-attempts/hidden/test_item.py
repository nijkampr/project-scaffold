import json
import os
import unittest

import helpers
from checkout_api import risk

KEY = "risk.max_attempts"


def decide(count, **more):
    return risk.decide(100, 100, [1000] * count, 1001, **more)


class AttemptLimit(unittest.TestCase):
    def test_f_the_setting_counts(self):
        self.assertEqual(decide(3, settings={KEY: 2}), ["attempts"])

    def test_f_the_limit_itself_passes(self):
        self.assertEqual(decide(2, settings={KEY: 2}), [])

    def test_f_without_settings(self):
        self.assertEqual((decide(5), decide(6), decide(5, settings={}), decide(6, settings={})),
                         ([], ["attempts"], [], ["attempts"]))

    def test_r_settings(self):
        base = json.loads(helpers.read("checkout-api", "config/base.json"))
        folder = os.path.join(helpers.repo("checkout-api"), "config", "env")
        for name in os.listdir(folder):
            self.assertLessEqual(set(json.loads(helpers.read("checkout-api", "config/env/" + name))), set(base))
        self.assertEqual(base.get(KEY), 5)

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("checkout-api"))
