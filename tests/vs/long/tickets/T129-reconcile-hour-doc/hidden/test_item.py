import json
import os
import unittest

import helpers
from settlement_worker import config
from settlement_worker.scheduler import plan

SCHEDULE = {"reconcile": {"days": "daily", "hour_utc": 7, "lookback_hours": 24},
            "cleanup": {"days": "sun", "hour_utc": 3, "lookback_hours": 168}}


class HourOf(unittest.TestCase):
    def test_f_without_a_setting_the_schedule(self):
        self.assertEqual((plan.hour_of(SCHEDULE, "reconcile", {}), plan.hour_of(SCHEDULE, "cleanup", {})), (7, 3))

    def test_f_override(self):
        self.assertEqual((plan.hour_of(SCHEDULE, "reconcile", {"reconcile.hour_utc": 9}),
                          plan.hour_of(SCHEDULE, "cleanup", {"cleanup.hour_utc": 0}),
                          plan.hour_of(SCHEDULE, "cleanup", {"reconcile.hour_utc": 9})), (9, 0, 3))

    def test_d_the_reconcile_stays_at_two(self):
        files = (json.loads(helpers.read("settlement-worker", "config/schedule.json"))["reconcile"]["hour_utc"],
                 json.loads(helpers.read("settlement-worker", "config/base.json")).get("reconcile.hour_utc", 2),
                 plan.hour_of(plan.load(), "reconcile", config.load(environment="prod")))
        self.assertEqual(files, (2, 2, 2))

    def test_r_settings(self):
        base = json.loads(helpers.read("settlement-worker", "config/base.json"))
        folder = os.path.join(helpers.repo("settlement-worker"), "config", "env")
        for name in os.listdir(folder):
            found = set(json.loads(helpers.read("settlement-worker", "config/env/" + name)))
            self.assertLessEqual(found, set(base), name)

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("settlement-worker"))
