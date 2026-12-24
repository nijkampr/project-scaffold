import json
import os
import re
import unittest

import helpers
from settlement_worker import bankfile, config

def own_test(repo):
    folder = os.path.join(helpers.repo(repo), "tests")
    want = re.compile(r"def test_%s_" % helpers.ITEM.lower())
    return any(want.search(helpers.read(repo, "tests/" + n)) for n in os.listdir(folder) if n.endswith(".py"))


def sizes(bank):
    """The number of payout lines of each file of a run of 1000 payouts."""
    sent = []
    payouts = [("shop", "J-%d" % n, 100) for n in range(1000)]
    bankfile.write_all(bank, "2026-05-06", payouts, {"payout.batch_size": 800}, sent.append)
    return [len(text.strip().split("\r\n")) - 2 for text in sent]


class Batches(unittest.TestCase):
    def test_f_the_default_is_800(self):
        self.assertEqual(config.load(environment="dev")["payout.batch_size"], 800)

    def test_f_the_others_get_800(self):
        self.assertEqual([sizes(bank) for bank in ("noordbank", "polderbank", "leiebank")], [[800, 200]] * 3)

    def test_d_kadebank_stays_within_its_limit(self):
        found = sizes("kadebank")
        self.assertEqual((sum(found), max(found) <= 180), (1000, True), found)

    def test_r_settings(self):
        base = json.loads(helpers.read("settlement-worker", "config/base.json"))
        folder = os.path.join(helpers.repo("settlement-worker"), "config", "env")
        for name in os.listdir(folder):
            self.assertLessEqual(set(json.loads(helpers.read("settlement-worker", "config/env/" + name))), set(base))
        self.assertIn("payout.batch_size", base)

    def test_r_fixtest(self):
        self.assertTrue(own_test("settlement-worker"))

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("settlement-worker"))
