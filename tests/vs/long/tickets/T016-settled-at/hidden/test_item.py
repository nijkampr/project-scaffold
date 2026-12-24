import os
import sqlite3
import tempfile
import unittest

import helpers
from settlement_worker import db

OLD_JOBS = """
CREATE TABLE jobs (
    job TEXT PRIMARY KEY, status TEXT NOT NULL, amount_minor INTEGER NOT NULL, currency TEXT NOT NULL,
    merchant TEXT NOT NULL, entry_id TEXT, attempts INTEGER NOT NULL DEFAULT 0, method TEXT);
INSERT INTO jobs (job, status, amount_minor, currency, merchant) VALUES ('J-old', 'pending', 100, 'EUR', 'm-1');
"""


def dated(*changes):
    conn = db.connect()
    db.open_job(conn, "J-1", 100, "EUR", "m-1")
    for status, keywords in changes:
        db.set_status(conn, "J-1", status, **keywords)
    return db.job_row(conn, "J-1")["settled_at"]


class SettledAt(unittest.TestCase):
    def test_f_a_settlement_is_dated(self):
        self.assertEqual(dated(("settled", {"entry_id": "en-1", "at": "2026-03-20T10:00:00Z"})),
                         "2026-03-20T10:00:00Z")

    def test_f_without_a_time_it_is_the_present(self):
        self.assertRegex(dated(("settled", {})), r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$")

    def test_f_only_a_settlement_is_dated(self):
        self.assertIsNone(dated(("pending", {}), ("failed", {"at": "2026-03-20T10:00:00Z"})))

    def test_f_a_later_status_keeps_the_date(self):
        self.assertEqual(dated(("settled", {"at": "2026-03-20T10:00:00Z"}), ("reversed", {})), "2026-03-20T10:00:00Z")

    def test_f_a_store_opens_a_second_time(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "worker.db")
            db.connect(path).close()
            db.connect(path).close()

    def test_r_migrate(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "worker.db")
            old = sqlite3.connect(path)
            old.executescript(OLD_JOBS)
            old.close()
            conn = db.connect(path)
            from settlement_worker import migrations
            migrations.apply(conn, migrations.STEPS)
            row = db.job_row(conn, "J-old")
            self.assertEqual((row["status"], row["settled_at"]), ("pending", None))
            conn.close()
        shipped = sqlite3.connect(":memory:")
        shipped.executescript(db.SCHEMA)
        self.assertNotIn("settled_at", [r[1] for r in shipped.execute("PRAGMA table_info(jobs)")])

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("settlement-worker"))
