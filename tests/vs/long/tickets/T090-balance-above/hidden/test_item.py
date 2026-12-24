import unittest

import helpers
from ledger_service import chart, db, migrations


def store(**owed):
    conn = db.connect()
    migrations.apply(conn, migrations.STEPS)
    for number, (merchant, amount) in enumerate(owed.items()):
        entry = "en-%d" % number
        conn.execute("INSERT INTO entries (entry_id, job, provider_ref) "
                     "VALUES (?, ?, 't-90')", (entry, "J-%d" % number))
        conn.executemany("INSERT INTO lines (entry_id, account, amount_minor) VALUES (?, ?, ?)",
                         [(entry, "cash", amount), (entry, "merchant:" + merchant, -amount)])
    return conn


def listed(conn, limit):
    return helpers.command(chart.main, ["above", str(limit)], conn)


def rows(lines):
    return [line for line in lines if not line.startswith("total=")]


class BalanceAbove(unittest.TestCase):
    def test_f_the_limit_itself(self):
        status, lines = listed(store(at=100, over=101, under=99, debtor=-500), 100)
        self.assertEqual((status, rows(lines)), (0, ["over 101"]))

    def test_f_largest_first(self):
        status, lines = listed(store(ash=500, cedar=900, birch=900, elm=1200), 100)
        self.assertEqual((status, rows(lines)), (0, ["elm 1200", "birch 900", "cedar 900", "ash 500"]))

    def test_r_money(self):
        self.assertEqual(rows(listed(store(big=9007199254740993), 100)[1]), ["big 9007199254740993"])

    def test_r_total(self):
        self.assertEqual((listed(store(a=200, b=300), 100)[1][-1:], listed(store(), 100)[1]),
                         (["total=2"], ["total=0"]))

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("ledger-service"))
