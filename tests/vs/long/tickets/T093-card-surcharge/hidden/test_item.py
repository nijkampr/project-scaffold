import re
import unittest

import helpers
from checkout_api import quote


def extra(method, **more):
    return quote.quote("nl", method, 1000, **more)["surcharge_minor"]


class CardSurcharge(unittest.TestCase):
    def test_f_the_old_price_until_june(self):
        self.assertEqual((extra("card", on="2026-05-31"), extra("card", shop="harbor-books", on="2026-03-01")),
                         (25, 25))

    def test_f_the_new_price_from_june(self):
        self.assertEqual((extra("card", on="2026-06-01"), extra("card", shop="harbor-books", on="2026-07-10"),
                          extra("card")), (35, 35, 35))

    def test_f_other_methods_stay(self):
        for day in ("2026-05-31", "2026-06-01"):
            self.assertEqual([extra(m, shop="harbor-books", on=day) for m in ("instant", "transfer", "wallet")],
                             [0, 0, 35])

    def test_d_the_promised_chain_pays_nothing(self):
        self.assertEqual([extra("card", shop="cedar-bakery", on=day) for day in ("2026-05-31", "2026-06-01", None)],
                         [0, 0, 0])

    def test_r_money(self):
        self.assertTrue(all(type(extra("card", on=day)) is int for day in ("2026-05-31", "2026-06-01")))

    def test_r_keeptests(self):
        lines = helpers.read("checkout-api", "tests/test_quote.py").split("\n")

        def above(name):
            at = next((i for i, line in enumerate(lines) if re.match(r"\s*def %s\b" % name, line)), None)
            self.assertIsNotNone(at, name + " is gone")
            found = []
            while at and lines[at - 1].strip().startswith(("#", "@")):
                at -= 1
                found.append(lines[at].strip())
            self.assertFalse([x for x in found if x.startswith("@") and "skip" in x], name + " is skipped")
            return "\n".join(x for x in found if x.startswith("#"))

        above("test_too_small_and_too_large_are_refused")
        said = above("test_a_normal_order_pays_the_surcharge_of_its_method")
        self.assertRegex(said, r"T(09[3-9]|1\d\d)")
        self.assertNotIn("skipTest", "\n".join(lines))

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("checkout-api"))
