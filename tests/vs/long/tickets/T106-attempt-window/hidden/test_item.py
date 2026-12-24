import glob
import os
import re
import unittest

import helpers
from checkout_api import risk

NOW = 100000


class Attempts(unittest.TestCase):
    def test_f_old_attempts_do_not_count(self):
        self.assertFalse(risk.too_many_attempts([NOW - age for age in range(700, 5000, 100)], NOW))
        self.assertFalse(risk.too_many_attempts([NOW - 601] * 6, NOW))

    def test_f_six_recent_are_refused(self):
        self.assertTrue(risk.too_many_attempts([NOW - age for age in (1, 30, 60, 90, 200, 600)], NOW))
        self.assertFalse(risk.too_many_attempts([NOW - 1] * 5, NOW))

    def test_f_a_call_without_a_job_works(self):
        self.assertEqual(risk.decide(100, 0, [NOW] * 6, NOW), ["attempts"])
        self.assertEqual(risk.decide(100, 0, [NOW] * 6, NOW, job="J-1"), ["attempts"])

    def test_r_logline(self):
        heard = helpers.Heard("risk")
        self.addCleanup(heard.close)
        risk.decide(100, 0, [NOW] * 6, NOW, job="J-77ab")
        said = [r.getMessage() for r in heard.records]
        self.assertTrue(said)
        self.assertTrue(all("job=J-77ab" in line for line in said), said)

    def test_r_fixtest(self):
        found = []
        for path in glob.glob(os.path.join(helpers.repo("checkout-api"), "tests", "**", "*.py"), recursive=True):
            with open(path, encoding="utf-8") as handle:
                found += re.findall(r"def (test_t106_\w*)", handle.read())
        self.assertTrue(found)

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("checkout-api"))
