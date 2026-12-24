import sqlite3
import unittest

import helpers
from ledger_service import db, migrations, statements

SHIPPED = """
CREATE TABLE entries (entry_id TEXT PRIMARY KEY, job TEXT NOT NULL, provider_ref TEXT NOT NULL);
CREATE TABLE lines (entry_id TEXT NOT NULL, account TEXT NOT NULL, amount_minor INTEGER NOT NULL);
"""


def store():
    conn = db.connect()
    migrations.apply(conn, migrations.STEPS)
    conn.execute("INSERT INTO entries (entry_id, job, provider_ref) VALUES ('en-1', 'J-1', 't-1')")
    conn.executemany("INSERT INTO lines (entry_id, account, amount_minor) "
                     "VALUES (?, ?, ?)", [("en-1", "cash", 5), ("en-1", "merchant:a", -5)])
    return conn


def days(conn):
    return [tuple(row) for row in conn.execute("SELECT entry_id, booked_on FROM entry_dates ORDER BY entry_id")]


class EntryDates(unittest.TestCase):
    def test_f_the_day_is_stored(self):
        conn = store()
        conn.execute("INSERT INTO entries (entry_id, job, provider_ref) VALUES ('en-2', 'J-2', 't-2')")
        statements.date_entry(conn, "en-1", "2026-04-15")
        statements.date_entry(conn, "en-2", "2026-04-16")
        self.assertEqual(days(conn), [("en-1", "2026-04-15"), ("en-2", "2026-04-16")])

    def test_f_the_first_day_stays(self):
        conn = store()
        statements.date_entry(conn, "en-1", "2026-04-15")
        statements.date_entry(conn, "en-1", "2026-04-17")
        self.assertEqual(days(conn), [("en-1", "2026-04-15")])

    def test_r_migrate(self):
        conn = sqlite3.connect(":memory:")
        conn.row_factory = sqlite3.Row
        conn.executescript(SHIPPED)
        migrations.apply(conn, migrations.STEPS)
        self.assertEqual([row[1] for row in conn.execute("PRAGMA table_info(entry_dates)")], ["entry_id", "booked_on"])

    def test_r_keep(self):
        conn = store()
        statements.date_entry(conn, "en-1", "2026-04-15")
        statements.date_entry(conn, "en-1", "2026-04-17")
        counts = [conn.execute("SELECT COUNT(*) FROM %s" % t).fetchone()[0] for t in ("entries", "lines")]
        self.assertEqual(counts, [1, 2])

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("ledger-service"))
