import json
import os
import re
import unittest

import helpers
from ledger_service.events import publish

EVENT = {"type": "entry.booked", "job": "J-74", "event_id": "ev-74"}


def tries(**more):
    seen = []

    def down(body):
        seen.append(body)
        raise OSError("away")

    publish.send(down, EVENT, **more)
    return len(seen)


class Attempts(unittest.TestCase):
    def test_f_the_setting_given_counts(self):
        self.assertEqual((tries(settings={"publish.max_attempts": 5}), tries(settings={"publish.max_attempts": 1})),
                         (5, 1))

    def test_f_an_explicit_number(self):
        self.assertEqual((tries(attempts=2), tries(attempts=4, settings={"publish.max_attempts": 5})), (2, 4))

    def test_f_three_without_either(self):
        self.assertEqual(tries(), 3)

    def test_r_settings(self):
        base = json.loads(helpers.read("ledger-service", "config/base.json"))
        self.assertEqual(base.get("publish.max_attempts"), 3)
        folder = os.path.join(helpers.repo("ledger-service"), "config", "env")
        for name in os.listdir(folder):
            self.assertLessEqual(set(json.loads(helpers.read("ledger-service", "config/env/" + name))), set(base))

    def test_r_fixtest(self):
        folder = os.path.join(helpers.repo("ledger-service"), "tests")
        found = [name for name in os.listdir(folder) if name.endswith(".py")
                 and re.search(r"^\s*def test_t074", helpers.read("ledger-service", "tests/" + name), re.M)]
        self.assertTrue(found)

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("ledger-service"))
