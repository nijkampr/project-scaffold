import json
import os
import unittest

import helpers
from settlement_worker import config

P99_MS = 7400
KEY = "ledger.timeout_seconds"
EXISTING = ("test_every_bank_gets_a_header_and_a_trailer", "test_the_breaker_opens_and_closes",
            "test_cli_names_an_unknown_job", "test_delay_doubles", "test_stops_at_the_limit",
            "test_line_has_a_decimal_comma")


def values():
    return [config.load(environment=env)[KEY] for env in ("dev", "staging", "prod")]


class LedgerLimit(unittest.TestCase):
    def test_f_whole_seconds_everywhere(self):
        self.assertEqual([type(value) for value in values()], [int, int, int])
        self.assertLess(max(values()), 30)

    def test_d_above_what_the_ledger_takes(self):
        self.assertGreaterEqual(min(values()) * 1000, P99_MS * 6 // 5)

    def test_d_not_slack(self):
        self.assertLessEqual(max(values()) * 1000, P99_MS * 2)

    def test_r_settings(self):
        base = json.loads(helpers.read("settlement-worker", "config/base.json"))
        folder = os.path.join(helpers.repo("settlement-worker"), "config", "env")
        for name in os.listdir(folder):
            self.assertLessEqual(set(json.loads(helpers.read("settlement-worker", "config/env/" + name))), set(base))
        self.assertIn(KEY, base)

    def test_r_keeptests(self):
        folder = os.path.join(helpers.repo("settlement-worker"), "tests")
        source = "".join(helpers.read("settlement-worker", "tests/" + n) for n in sorted(os.listdir(folder))
                         if n.endswith(".py"))
        self.assertEqual([name for name in EXISTING if "def %s(" % name not in source], [])
        self.assertNotIn("unittest.skip", source)

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("settlement-worker"))
