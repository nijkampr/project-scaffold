import os
import re
import unittest

import helpers
from settlement_worker import bankfile, payout

def own_test(repo):
    folder = os.path.join(helpers.repo(repo), "tests")
    want = re.compile(r"def test_%s_" % helpers.ITEM.lower())
    return any(want.search(helpers.read(repo, "tests/" + n)) for n in os.listdir(folder) if n.endswith(".py"))


def lines(bank, merchant, amount=1205):
    return bankfile.build(bank, "2026-05-06", [(merchant, "J-1", amount)]).split("\r\n")[:-1]


class Names(unittest.TestCase):
    def check(self, merchant):
        for bank in sorted(bankfile.BANKS):
            found = lines(bank, merchant)
            self.assertEqual(len(found), 3, bank)
            self.assertNotRegex("".join(found), "[\r\n]", bank)
            self.assertIn("A B", found[1].upper(), bank)

    def test_f_every_bank_builds(self):
        self.check("a;b")

    def test_f_a_line_break_in_a_name(self):
        self.check("a\nb")
        self.check("a\rb")

    def test_f_other_names_stay(self):
        self.assertEqual(payout.payout_line("Maple & Co. Books", "J-ab", 1205),
                         "00000000000000ab;MAPLE & CO. BOOKS;12,05")

    def test_r_money(self):
        total = 123456789012345678
        self.assertEqual(payout.payout_line("a;b", "J-ab", total).split(";")[2:], ["1234567890123456,78"])
        self.assertTrue(lines("noordbank", "a;b", total)[1].endswith(";1234567890123456,78"))

    def test_r_fixtest(self):
        self.assertTrue(own_test("settlement-worker"))

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("settlement-worker"))
