import unittest

import helpers
from ledger_service import integrity


class Summary(unittest.TestCase):
    def test_f_every_check_is_named(self):
        found = {"unbalanced": [], "empty": ["e-1"], "twice": []}
        self.assertEqual(integrity.summary(found), "empty 1, twice 0, unbalanced 0")

    def test_f_findings_everywhere(self):
        found = {"unbalanced": ["a", "b"], "empty": ["c"], "twice": ["J-1"]}
        self.assertEqual(integrity.summary(found), "empty 1, twice 1, unbalanced 2")

    def test_f_all_zero_is_nothing(self):
        self.assertEqual(integrity.summary({"unbalanced": [], "empty": [], "twice": []}), "nothing")

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("ledger-service"))
