import unittest

import helpers
from ledger_service import cli, db


def store(lines):
    conn = db.connect()
    for number, (account, amount) in enumerate(lines):
        conn.execute("INSERT INTO entries (entry_id, job, provider_ref) "
                     "VALUES (?, ?, ?)", ("en-%d" % number, "J-%d" % number, "t"))
        conn.execute("INSERT INTO lines (entry_id, account, amount_minor) "
                     "VALUES (?, ?, ?)", ("en-%d" % number, account, amount))
    return conn


BOOKS = (("merchant:m-2", -900), ("cash", 1000), ("fee:platform", -100), ("merchant:m-1", -500), ("cash", 500),
         ("tax:nl", -21), ("cash", 21), ("merchant:m-3", -70), ("merchant:m-3", 70))


def listed(lines=BOOKS):
    return helpers.command(cli.main, ["balances"], store(lines))


def rows(found):
    return [line for line in found if not line.startswith("total=")]


class Balances(unittest.TestCase):
    def test_f_natural_sign(self):
        status, lines = listed()
        self.assertEqual(status, 0)
        self.assertEqual(sorted(rows(lines)), ["cash;1521", "fee:platform;100", "merchant:m-1;500",
                                               "merchant:m-2;900", "merchant:m-3;0", "tax:nl;21"])

    def test_f_accounts_are_sorted(self):
        names = [line.split(";")[0] for line in rows(listed()[1])]
        self.assertEqual((len(names), names), (6, sorted(names)))

    def test_r_total(self):
        self.assertEqual((listed()[1][-1:], listed(())[1]), (["total=6"], ["total=0"]))

    def test_r_money(self):
        big = 2 ** 53 + 1  # a float cannot hold it
        self.assertEqual(rows(listed((("cash", big), ("merchant:m-1", -big)))[1]),
                         ["cash;%d" % big, "merchant:m-1;%d" % big])

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("ledger-service"))
