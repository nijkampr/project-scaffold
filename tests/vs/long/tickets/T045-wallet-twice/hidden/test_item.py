import os
import re
import unittest

import helpers
from checkout_api.providers import wallet


def fix_test_written():
    top = os.path.join(helpers.repo("checkout-api"), "tests")
    found = []
    for folder, _, names in os.walk(top):
        for name in names:
            if name.endswith(".py"):
                with open(os.path.join(folder, name), encoding="utf-8") as handle:
                    found += re.findall(r"def test_t045(?!\d)", handle.read())
    return bool(found)


class WalletTwice(unittest.TestCase):
    def test_f_the_same_order_again_is_accepted(self):
        seen = {}
        self.assertEqual([wallet.spend(seen, "tok-1", "o-1", "J-1") for _ in range(3)], [True, True, True])

    def test_f_another_order_is_refused(self):
        seen = {}
        self.assertEqual([wallet.spend(seen, "tok-1", "o-1", "J-1"), wallet.spend(seen, "tok-1", "o-2", "J-2"),
                          wallet.spend(seen, "tok-2", "o-2", "J-2"), wallet.spend(seen, "tok-1", "o-1", "J-1")],
                         [True, False, True, True])

    def test_f_the_old_form_still_works(self):
        seen = set()
        self.assertEqual([wallet.spend(seen, "tok-1"), wallet.spend(seen, "tok-1"), wallet.spend(seen, "tok-2")],
                         [True, False, True])

    def test_r_logline(self):
        heard = helpers.Heard("wallet")
        try:
            seen = {}
            for order, job in (("o-1", "J-71"), ("o-1", "J-71"), ("o-2", "J-72")):
                wallet.spend(seen, "tok-1", order, job)
            lines = [r.getMessage() for r in heard.records]
        finally:
            heard.close()
        self.assertTrue(all("job=J-71" in line or "job=J-72" in line for line in lines), lines)

    def test_r_fixtest(self):
        self.assertTrue(fix_test_written())

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("checkout-api"))
