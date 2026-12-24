import datetime as dt
import json
import os
import unittest

import helpers
from ledger_service import batch, config


def due(month, day, settings):
    return bool(batch.due(dt.date(2026, month, day), settings))


ON = {"batch.day_of_month": 1, "batch.first_working_day": True}


class BatchDay(unittest.TestCase):
    def test_f_a_sunday_first(self):
        self.assertEqual((due(3, 1, ON), due(3, 2, ON), due(3, 3, ON)), (False, True, False))

    def test_f_a_saturday_first(self):
        self.assertEqual((due(8, 1, ON), due(8, 3, ON)), (False, True))

    def test_f_a_weekday_first(self):
        self.assertEqual((due(4, 1, ON), due(4, 2, ON)), (True, False))

    def test_f_default_as_before(self):
        settings = config.load(environment="prod")
        self.assertEqual((due(3, 1, settings), due(3, 2, settings)), (True, False))

    def test_f_another_day_of_the_month(self):
        settings = {"batch.day_of_month": 3, "batch.first_working_day": False}
        self.assertEqual((due(3, 1, settings), due(3, 3, settings)), (False, True))

    def test_r_settings(self):
        base = json.loads(helpers.read("ledger-service", "config/base.json"))
        self.assertIs(base.get("batch.first_working_day"), False)
        folder = os.path.join(helpers.repo("ledger-service"), "config", "env")
        for name in os.listdir(folder):
            self.assertLessEqual(set(json.loads(helpers.read("ledger-service", "config/env/" + name))), set(base), name)

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("ledger-service"))
