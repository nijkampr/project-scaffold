import os
import re
import unittest

import helpers
from checkout_api import config, provider

def own_test(repo):
    folder = os.path.join(helpers.repo(repo), "tests")
    want = re.compile(r"def test_%s_" % helpers.ITEM.lower())
    return any(want.search(helpers.read(repo, "tests/" + n)) for n in os.listdir(folder) if n.endswith(".py"))


def run(failures):
    waited, left = [], [failures]

    def call(payment, **kwargs):
        if left[0]:
            left[0] -= 1
            raise TimeoutError
        return "succeeded"

    # what a host has, so every setting with a default is there, with the two this is about
    settings = dict(config.load(environment="prod"), **{"provider.timeout_seconds": 5, "provider.max_attempts": 3})
    try:
        answer = provider.authorise(call, "pay_1", "J-1", settings, sleep=waited.append)
    except provider.Unreachable:
        answer = None
    return answer, waited


class Pauses(unittest.TestCase):
    def test_f_one_then_two_seconds(self):
        self.assertEqual(run(2), ("succeeded", [1, 2]))

    def test_f_no_pause_without_a_failure(self):
        self.assertEqual(run(0), ("succeeded", []))

    def test_f_no_pause_after_the_last(self):
        self.assertEqual(run(9), (None, [1, 2]))

    def test_r_fixtest(self):
        self.assertTrue(own_test("checkout-api"))

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("checkout-api"))
