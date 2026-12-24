import unittest

import helpers
from ledger_service import cli, db


def store():
    conn = db.connect()
    for entry, merchant, value in (("en-9", "a", -900), ("en-1", "b", -50), ("en-2", "a", 300)):
        conn.execute("INSERT INTO entries (entry_id, job, provider_ref) VALUES (?, ?, ?)", (entry, "J-" + entry, "t"))
        conn.execute("INSERT INTO lines (entry_id, account, amount_minor) "
                     "VALUES (?, ?, ?)", (entry, "merchant:" + merchant, value))
        conn.execute("INSERT INTO lines (entry_id, account, amount_minor) VALUES (?, 'cash', ?)", (entry, -value))
    return conn


def printed(*args):
    status, lines = helpers.command(cli.main, ["statement"] + list(args), store())
    return status, [x for x in lines if not x.startswith("total=")], lines


class Statement(unittest.TestCase):
    def test_f_bookings_in_order_with_a_running_balance(self):
        self.assertEqual(printed("a")[:2], (0, ["en-9;900;900", "en-2;-300;600"]))

    def test_f_the_opening_balance(self):
        self.assertEqual(printed("a", "--opening", "100")[:2], (0, ["en-9;900;1000", "en-2;-300;700"]))

    def test_f_a_merchant_without_bookings(self):
        self.assertEqual(printed("nobody")[:2], (0, []))

    def test_r_total(self):
        self.assertEqual((printed("a")[2][-1:], printed("nobody")[2]), (["total=2"], ["total=0"]))

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("ledger-service"))
