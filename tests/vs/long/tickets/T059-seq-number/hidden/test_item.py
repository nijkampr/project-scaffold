import importlib
import os
import re
import unittest

import helpers
from settlement_worker import bankfile

def own_test(repo):
    folder = os.path.join(helpers.repo(repo), "tests")
    want = re.compile(r"def test_%s_" % helpers.ITEM.lower())
    return any(want.search(helpers.read(repo, "tests/" + n)) for n in os.listdir(folder) if n.endswith(".py"))


def headers(bank, times=1):
    importlib.reload(bankfile)
    runs = []
    for _ in range(times):
        sent = []
        bankfile.write_all(bank, "2026-05-06", [("a", "J-1", 1), ("b", "J-2", 2)], {"payout.batch_size": 1},
                           sent.append)
        runs.append([text.split("\r\n")[0] for text in sent])
    return runs


class Sequence(unittest.TestCase):
    def test_f_the_files_of_a_run_are_numbered(self):
        self.assertEqual(headers("leiebank"), [["DATE=2026-05-06|SEQ=1", "DATE=2026-05-06|SEQ=2"]])

    def test_f_a_rerun_numbers_the_same(self):
        first, second = headers("leiebank", 2)
        self.assertEqual(first, second)

    def test_f_build_takes_the_number(self):
        payouts = [("a", "J-1", 1)]
        found = [bankfile.build("leiebank", "2026-05-06", payouts, **more).split("\r\n")[0]
                 for more in ({}, {"sequence": 7})]
        self.assertEqual(found, ["DATE=2026-05-06|SEQ=1", "DATE=2026-05-06|SEQ=7"])

    def test_f_other_headers_stay(self):
        found = [headers(bank)[0][1] for bank in ("noordbank", "polderbank", "kadebank")]
        self.assertEqual(found, ["H;NOORD;20260506", "POLDER,2026-05-06",
                                 "0%-8s%-31s" % ("20260506", "KADEBANK PAYOUT")])

    def test_r_fixtest(self):
        self.assertTrue(own_test("settlement-worker"))

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("settlement-worker"))
