import unittest

import helpers
from ledger_service import book, db, migrations

SHIPPED = (("0001_periods", "CREATE TABLE IF NOT EXISTS closed_periods (period TEXT PRIMARY KEY, "
                            "closed_by TEXT NOT NULL);"),
           ("0002_outbox", "CREATE TABLE IF NOT EXISTS outbox (id INTEGER PRIMARY KEY AUTOINCREMENT, "
                           "body TEXT NOT NULL, sent INTEGER DEFAULT 0);"))


def annotated(conn):
    book.write(conn, {"entry_id": "en-1", "job": "J-1", "provider_ref": "t",
                      "lines": [("cash", 500), ("merchant:m", -500)]})
    book.annotate(conn, "en-1", "paid twice by the shopper")
    book.annotate(conn, "en-1", "second one sent back")
    return conn


def store():
    conn = db.connect()
    migrations.apply(conn, migrations.STEPS)
    return conn


class Remarks(unittest.TestCase):
    def test_f_both_are_kept(self):
        conn = annotated(store())
        rows = [tuple(row) for row in conn.execute("SELECT entry_id, text, at FROM entry_remarks")]
        self.assertEqual(sorted(row[:2] for row in rows),
                         [("en-1", "paid twice by the shopper"), ("en-1", "second one sent back")])
        self.assertTrue(all(isinstance(row[2], str) and row[2] for row in rows), rows)

    def test_r_keep(self):
        conn = annotated(store())
        self.assertEqual([tuple(row) for row in conn.execute("SELECT entry_id, job FROM entries")], [("en-1", "J-1")])
        self.assertEqual(sorted(tuple(row) for row in conn.execute("SELECT account, amount_minor FROM lines")),
                         [("cash", 500), ("merchant:m", -500)])

    def test_r_migrate(self):
        self.assertTrue(any("entry_remarks" in script for name, script in migrations.STEPS
                            if name not in ("0001_periods", "0002_outbox")))
        old = db.connect()
        migrations.apply(old, SHIPPED)
        migrations.apply(old, migrations.STEPS)
        columns = [row[1] for row in old.execute("PRAGMA table_info(entry_remarks)")]
        self.assertLessEqual({"entry_id", "text", "at"}, set(columns))

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("ledger-service"))
