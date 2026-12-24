import datetime as dt
import os
import re
import unittest

import helpers
from settlement_worker import bankfile, calendar

def own_test(repo):
    folder = os.path.join(helpers.repo(repo), "tests")
    want = re.compile(r"def test_%s_" % helpers.ITEM.lower())
    return any(want.search(helpers.read(repo, "tests/" + n)) for n in os.listdir(folder) if n.endswith(".py"))


def written(run_date):
    sent = []
    count = bankfile.write_all("noordbank", run_date, [("shop", "J-1", 1205)], {"payout.batch_size": 500},
                               sent.append)
    return count, len(sent)


class ClosedDays(unittest.TestCase):
    def test_f_all_three_days(self):
        days = (dt.date(2026, 5, 14), dt.date(2026, 5, 25), dt.date(2026, 12, 31))
        self.assertEqual([calendar.is_banking_day(day) for day in days], [False, False, False])

    def test_f_no_file_on_a_closed_day(self):
        self.assertEqual(written("2026-05-14"), (0, 0))

    def test_f_no_file_at_the_weekend(self):
        self.assertEqual(written("2026-05-09"), (0, 0))

    def test_f_the_day_before_is_as_it_was(self):
        self.assertEqual(written("2026-05-13"), (1, 1))

    def test_r_fixtest(self):
        self.assertTrue(own_test("settlement-worker"))

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("settlement-worker"))
