import os
import re
import unittest

import helpers
from checkout_api.gateway import ratelimit

def own_test(repo):
    folder = os.path.join(helpers.repo(repo), "tests")
    want = re.compile(r"def test_%s_" % helpers.ITEM.lower())
    return any(want.search(helpers.read(repo, "tests/" + n)) for n in os.listdir(folder) if n.endswith(".py"))


class ClockStep(unittest.TestCase):
    def test_f_an_early_time_takes_nothing_away(self):
        bucket = ratelimit.Bucket(2, 1, now=0)
        self.assertEqual((bucket.take(10), bucket.take(0)), (True, True))

    def test_f_an_early_time_adds_nothing(self):
        bucket = ratelimit.Bucket(2, 1, now=0)
        self.assertEqual([bucket.take(at) for at in (10, 10, 0)], [True, True, False])

    def test_f_refill_counts_from_the_latest_time(self):
        bucket = ratelimit.Bucket(2, 1, now=0)
        for at in (10, 10, 0):
            bucket.take(at)
        self.assertEqual((bucket.take(10.5), bucket.take(11)), (False, True))

    def test_r_fixtest(self):
        self.assertTrue(own_test("checkout-api"))

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("checkout-api"))
