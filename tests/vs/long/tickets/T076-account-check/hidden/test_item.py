import unittest

import helpers
from ledger_service import book, chart, db, migrations


def store():
    conn = db.connect()
    migrations.apply(conn, migrations.STEPS)
    return conn


def entry(other):
    return {"entry_id": "en-J-76", "job": "J-76", "provider_ref": "t-76", "lines": [("cash", 500), (other, -500)]}


def kept(conn):
    return tuple(conn.execute("SELECT COUNT(*) FROM %s" % table).fetchone()[0] for table in ("entries", "lines"))


def rows(lines):
    return [line for line in lines if not line.startswith("total=")]


class AccountCheck(unittest.TestCase):
    def test_f_nothing_is_stored(self):
        conn = store()
        with self.assertRaises(ValueError):
            book.write(conn, entry("merchnat:1"))
        self.assertEqual(kept(conn), (0, 0))

    def test_f_an_owner_is_needed(self):
        for account in ("merchant", "reserve"):
            conn = store()
            with self.assertRaises(ValueError):
                book.write(conn, entry(account))
            self.assertEqual(kept(conn), (0, 0), account)

    def test_f_a_good_booking_is_stored(self):
        conn = store()
        book.write(conn, entry("merchant:1"))
        self.assertEqual(kept(conn), (1, 2))

    def test_f_one_group(self):
        status, lines = helpers.command(chart.main, ["tax"], store())
        self.assertEqual((status, rows(lines)), (0, ["tax credit"]))

    def test_f_every_group(self):
        status, lines = helpers.command(chart.main, [], store())
        found = rows(lines)
        self.assertEqual((status, found), (0, sorted(found)))
        self.assertLessEqual({"cash debit", "merchant credit", "reserve credit", "fee credit"}, set(found))

    def test_r_notfound(self):
        self.assertEqual(helpers.command(chart.main, ["gold"], store()), (2, ["not found"]))

    def test_r_total(self):
        lines = helpers.command(chart.main, [], store())[1]
        self.assertEqual(lines[-1], "total=%d" % (len(lines) - 1))

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("ledger-service"))
