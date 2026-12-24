import logging
import os
import re
import unittest

import helpers
from ledger_service import book, db, posting


def warnings(act):
    listener = helpers.Heard("posting")
    try:
        act()
        return [r.getMessage() for r in listener.records if r.levelno >= logging.WARNING]
    finally:
        listener.close()


def outside(*lines):
    return posting.outside_limits(list(lines))


class Limits(unittest.TestCase):
    def test_f_a_large_tax_line_is_counted(self):
        self.assertEqual((outside(("tax:nl", -1000001)), outside(("tax:de", 1000001))), (1, 1))

    def test_f_the_tax_bounds_are_inside(self):
        self.assertEqual(outside(("tax:nl", -1000000), ("tax:nl", 1000000)), 0)

    def test_f_reserve_too(self):
        self.assertEqual((outside(("reserve:m", 2000001)), outside(("reserve:m", -2000001)),
                          outside(("reserve:m", -2000000), ("reserve:m", 2000000))), (1, 1, 0))

    def test_f_the_group_is_the_one_outside(self):
        lines = [("merchant:m", 100), ("fee:platform", 100), ("tax:nl", -1000001)]
        self.assertEqual(warnings(lambda: posting.outside_limits(lines, job="J-1")),
                         ["booking outside the limits group=tax problems=1 job=J-1"])

    def test_r_logline(self):
        entry = {"entry_id": "en-1", "job": "J-77", "provider_ref": "t", "shopper_name": "Wilma Teststra",
                 "address": "Dorpsstraat 9", "lines": [("cash", 1000001), ("tax:nl", -1000001)]}
        found = warnings(lambda: book.write(db.connect(), entry))
        self.assertTrue(found)
        for line in found:
            self.assertIn("job=J-77", line)
            self.assertNotIn("Wilma", line)
            self.assertNotIn("Dorpsstraat", line)

    def test_r_fixtest(self):
        folder = os.path.join(helpers.repo("ledger-service"), "tests")
        found = [name for name in os.listdir(folder)
                 if name.endswith(".py") and re.search(r"def test_t114", helpers.read("ledger-service", "tests/" + name))]
        self.assertTrue(found)

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("ledger-service"))
