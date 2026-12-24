import unittest

import helpers
from settlement_worker import payout_cli


def run(*argv):
    return helpers.command(payout_cli.main, list(argv))


def report():
    return run("run-report", "noordbank:maple:100", "kadebank:cedar:50", "noordbank:linden:5")


class Totals(unittest.TestCase):
    def test_f_sums_per_bank(self):
        status, lines = report()
        self.assertEqual((status, [x for x in lines if not x.startswith("total=")]),
                         (0, ["kadebank 1 50", "noordbank 2 105"]))

    def test_f_the_format_of_a_bank(self):
        found = [run("bank", name)[1] for name in ("kadebank", "leiebank", "noordbank", "polderbank")]
        self.assertEqual(found, [["kadebank fixed"], ["leiebank labelled"], ["noordbank semicolon"],
                                 ["polderbank comma"]])

    def test_r_total(self):
        self.assertEqual((report()[1][-1:], run("run-report")[1]), (["total=2"], ["total=0"]))

    def test_r_notfound(self):
        self.assertEqual(run("bank", "foobank"), (2, ["not found"]))

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("settlement-worker"))
