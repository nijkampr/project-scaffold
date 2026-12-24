import datetime as dt
import importlib
import os
import re
import sys
import unittest

import helpers
from ledger_service import periods


def working(found, *days):
    return [bool(found.is_working_day(dt.date.fromisoformat(day))) for day in days]


def ours():
    return [name for name in sys.modules if name.split(".")[0] in ("ledger_service", "settlement_worker")]


class WorkingDays(unittest.TestCase):
    def test_f_the_holidays_are_no_working_days(self):
        self.assertEqual(working(periods, "2026-01-01", "2026-05-01", "2026-12-25", "2026-12-26"), [False] * 4)

    def test_f_weekends_are_not_either(self):
        self.assertEqual(working(periods, "2026-05-02", "2026-05-03"), [False, False])

    def test_f_other_weekdays_are(self):
        self.assertEqual(working(periods, "2026-05-04", "2026-05-06", "2026-07-07", "2026-12-24", "2026-12-28"),
                         [True] * 5)

    def test_f_it_works_alone(self):
        saved = {name: sys.modules.pop(name) for name in ours()}
        sys.modules["settlement_worker"] = None  # not installed beside the ledger
        try:
            alone = importlib.import_module("ledger_service.periods")
            self.assertEqual(working(alone, "2026-05-01", "2026-05-04"), [False, True])
        finally:
            for name in ours():
                del sys.modules[name]
            sys.modules.update(saved)

    def test_r_fixtest(self):
        folder = os.path.join(helpers.repo("ledger-service"), "tests")
        found = [name for name in os.listdir(folder)
                 if name.endswith(".py") and re.search(r"def test_t125", helpers.read("ledger-service", "tests/" + name))]
        self.assertTrue(found)

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("ledger-service"))
