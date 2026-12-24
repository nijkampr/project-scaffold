import datetime as dt
import unittest

import helpers
from ledger_service import db, migrations, periods

SHIPPED = (("0001_periods", "CREATE TABLE IF NOT EXISTS closed_periods (period TEXT PRIMARY KEY, "
                            "closed_by TEXT NOT NULL);"),
           ("0002_outbox", "CREATE TABLE IF NOT EXISTS outbox (id INTEGER PRIMARY KEY AUTOINCREMENT, "
                           "body TEXT NOT NULL, sent INTEGER DEFAULT 0);"))
JULY = [dt.date(2026, 7, day) for day in range(1, 32)]


def store():
    conn = db.connect()
    migrations.apply(conn, migrations.STEPS)
    return conn


def runs(conn):
    return [tuple(row) for row in conn.execute("SELECT period, ran_on FROM period_runs")]


class AutoClose(unittest.TestCase):
    def test_f_one_day_of_a_month_closes_the_one_before(self):
        conn = store()
        found = [(day, periods.auto_close(conn, day)) for day in JULY]
        closing = [(day, period) for day, period in found if period is not None]
        self.assertEqual([period for _, period in closing], ["2026-06"])
        self.assertEqual(runs(conn), [("2026-06", closing[0][0].isoformat())])
        row = conn.execute("SELECT closed_by FROM closed_periods WHERE period = '2026-06'").fetchone()
        self.assertEqual(row[0], "system")
        self.assertIsNone(periods.auto_close(conn, closing[0][0]))

    def test_f_a_closed_month_is_left_alone(self):
        conn = store()
        periods.close(conn, "2026-06", "Ines")
        self.assertEqual({periods.auto_close(conn, day) for day in JULY}, {None})
        self.assertEqual(runs(conn), [])

    def test_d_on_the_fifth_banking_day(self):
        conn = store()
        self.assertEqual([periods.auto_close(conn, dt.date(2026, 7, day)) for day in (5, 6, 7)],
                         [None, None, "2026-06"])

    def test_r_migrate(self):
        self.assertTrue(any("period_runs" in script for name, script in migrations.STEPS
                            if name not in ("0001_periods", "0002_outbox")))
        old = db.connect()
        migrations.apply(old, SHIPPED)
        migrations.apply(old, migrations.STEPS)
        columns = [row[1] for row in old.execute("PRAGMA table_info(period_runs)")]
        self.assertLessEqual({"period", "ran_on"}, set(columns))

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("ledger-service"))
