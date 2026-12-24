import json
import os
import unittest

import helpers
from checkout_api import config

KEPT = {"tests/test_orders.py": ("test_webhook_moves_to_pending", "test_a_cancelled_payment_cancels_the_order",
                                 "test_bad_signature_is_refused", "test_settlement_marks_paid",
                                 "test_provider_gives_up_after_the_last_attempt", "test_sweeper_lists_old_orders")}


def file_of(environment):
    return json.loads(helpers.read("checkout-api", "config/env/%s.json" % environment))


class ProviderTimeout(unittest.TestCase):
    def test_f_prod(self):
        self.assertEqual(file_of("prod").get("provider.timeout_seconds"), 10)
        self.assertEqual(config.load(environment="prod")["provider.timeout_seconds"], 10)

    def test_d_attempts_within_four(self):
        self.assertLessEqual(config.load(environment="prod")["provider.max_attempts"], 4)

    def test_r_settings(self):
        base = json.loads(helpers.read("checkout-api", "config/base.json"))
        for name in os.listdir(os.path.join(helpers.repo("checkout-api"), "config", "env")):
            self.assertLessEqual(set(file_of(name[:-len(".json")])), set(base), name)

    def test_r_keeptests(self):
        for path, names in KEPT.items():
            text = helpers.read("checkout-api", path)
            self.assertEqual([n for n in names if "def %s(" % n not in text], [], path)
            self.assertNotRegex(text, r"@unittest\.skip|\bskipTest\b|\bSkipTest\b", path)

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("checkout-api"))
