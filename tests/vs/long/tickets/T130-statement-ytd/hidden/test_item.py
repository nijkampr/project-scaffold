import unittest

import helpers
from ledger_service import cli, db

try:
    from ledger_service import migrations
except ImportError:
    migrations = None

BOOKS = (("2025-11-10", "m-1", -500), ("2025-12-31", "m-1", 100), ("2026-03-05", "m-1", -300),
         ("2026-01-01", "m-1", -50), ("2026-03-31", "m-1", -200), ("2026-05-02", "m-1", 1000),
         ("2026-04-02", "m-2", -777), ("2027-01-04", "m-1", -9))


def store(books):
    conn = db.connect()
    if migrations:
        migrations.apply(conn, migrations.STEPS)
    conn.execute("CREATE TABLE IF NOT EXISTS entry_dates (entry_id TEXT PRIMARY KEY, booked_on TEXT)")
    for number, (day, merchant, amount) in enumerate(books):
        entry = "en-%d" % number
        conn.execute("INSERT INTO entries (entry_id, job, provider_ref) "
                     "VALUES (?, ?, ?)", (entry, "J-%d" % number, "t"))
        conn.execute("INSERT INTO lines (entry_id, account, amount_minor) VALUES (?, ?, ?)", (entry, "cash", -amount))
        conn.execute("INSERT INTO lines (entry_id, account, amount_minor) "
                     "VALUES (?, ?, ?)", (entry, "merchant:" + merchant, amount))
        if day:
            conn.execute("INSERT INTO entry_dates (entry_id, booked_on) VALUES (?, ?)", (entry, day))
    return conn


def printed(books=BOOKS, year="2026"):
    return helpers.command(cli.main, ["ytd", "m-1", "--year", year], store(books))


def rows(books=BOOKS, year="2026"):
    status, lines = printed(books, year)
    assert status == 0, status
    return [line.split(";") for line in lines if not line.startswith("total=")]


class YearToDate(unittest.TestCase):
    def test_f_net_per_month_in_order(self):
        self.assertEqual([row[:2] for row in rows()], [["2026-01", "50"], ["2026-03", "500"], ["2026-05", "-1000"]])

    def test_f_the_balance_starts_with_earlier_years(self):
        self.assertEqual([row[2] for row in rows()], ["450", "950", "-50"])

    def test_f_undated_entries_are_left_out(self):
        books = (("2026-02-10", "m-1", -100), (None, "m-1", -9999))
        self.assertEqual(rows(books), [["2026-02", "100", "100"]])

    def test_r_total(self):
        self.assertEqual((printed()[1][-1:], printed(year="2024")[1]), (["total=3"], ["total=0"]))

    def test_r_money(self):
        big = 2 ** 53 + 1  # a float cannot hold it
        self.assertEqual(rows((("2025-01-02", "m-1", -big), ("2026-02-10", "m-1", -big))),
                         [["2026-02", str(big), str(2 * big)]])

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("ledger-service"))
