import unittest

import helpers
from checkout_api import cli, orders


def store():
    conn = orders.connect()
    for order, created, status in (("o-new", 500, "new"), ("o-old", 100, "pending"), ("o-paid", 50, "paid"),
                                   ("o-edge", 900, "pending"), ("o-fail", 60, "failed")):
        orders.create(conn, order, "pay", "J-" + order, 700, "shop", now=created)
        orders.set_status(conn, "J-" + order, status)
    return conn


def printed(older, now="1000"):
    status, lines = helpers.command(cli.main, ["waiting", "--older-than", older, "--now", now], store())
    return status, [x for x in lines if not x.startswith("total=")], lines


class Waiting(unittest.TestCase):
    def test_f_open_orders_longest_waiting_first(self):
        self.assertEqual(printed("99")[:2], (0, ["o-old pending 700", "o-new new 700", "o-edge pending 700"]))

    def test_f_exactly_that_old_is_not_late(self):
        self.assertEqual(printed("100")[1], ["o-old pending 700", "o-new new 700"])

    def test_f_nothing_late(self):
        self.assertEqual(printed("5000")[:2], (0, []))

    def test_r_total(self):
        self.assertEqual((printed("100")[2][-1:], printed("5000")[2]), (["total=2"], ["total=0"]))

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("checkout-api"))
