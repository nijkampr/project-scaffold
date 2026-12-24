import unittest

import helpers
from checkout_api import shop_cli

ROWS = [("harbor-books", 100), ("amber-studio", 50), ("harbor-books", 5)]
OURS = [("maple-lab", 900), ("cedar-sandbox", 1), ("copper-demo", 70)]


def printed(rows):
    status, lines = helpers.command(shop_cli.main, ["volume", "2026-05"] + ["%s:%d" % r for r in rows])
    return status, [x for x in lines if not x.startswith("total=")], lines


class Volume(unittest.TestCase):
    def test_f_sums_per_shop_in_order(self):
        self.assertEqual([tuple(x) for x in shop_cli.volume(ROWS)], [("amber-studio", 50), ("harbor-books", 105)])
        self.assertEqual(printed(ROWS)[:2], (0, ["amber-studio 50", "harbor-books 105"]))

    def test_f_a_real_shop_named_like_one_stays(self):
        rows = [("copper-demolition", 3), ("maple-labels", 2), ("cedar-sandboxes", 4)]
        self.assertEqual([tuple(x) for x in shop_cli.volume(rows)],
                         [("cedar-sandboxes", 4), ("copper-demolition", 3), ("maple-labels", 2)])

    def test_d_our_test_shops_are_left_out(self):
        self.assertEqual([tuple(x) for x in shop_cli.volume(OURS + ROWS[1:2])], [("amber-studio", 50)])
        self.assertEqual(printed(OURS)[:2], (0, []))

    def test_r_total(self):
        self.assertEqual((printed(ROWS)[2][-1], printed([])[2]), ("total=2", ["total=0"]))

    def test_r_money(self):
        self.assertTrue(all(type(total) is int for _, total in shop_cli.volume(ROWS)))

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("checkout-api"))
