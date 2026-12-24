import unittest

import helpers
from ledger_service import db, integrity, migrations, periods


def store(entries, dates=None):
    """entries: (entry id, job). dates: {entry id: day}, None for a store without the table."""
    conn = db.connect()
    migrations.apply(conn, migrations.STEPS)
    if dates is None:
        conn.execute("DROP TABLE IF EXISTS entry_dates")
    else:
        conn.execute("CREATE TABLE IF NOT EXISTS entry_dates (entry_id TEXT PRIMARY KEY, booked_on TEXT)")
    for entry_id, job in entries:
        conn.execute("INSERT INTO entries (entry_id, job, provider_ref) VALUES (?, ?, 't-88')", (entry_id, job))
        conn.executemany("INSERT INTO lines (entry_id, account, amount_minor) "
                         "VALUES (?, ?, ?)", [(entry_id, "cash", 5), (entry_id, "merchant:a", -5)])
    for entry_id, day in (dates or {}).items():
        conn.execute("INSERT INTO entry_dates (entry_id, booked_on) VALUES (?, ?)", (entry_id, day))
    periods.close(conn, "2026-04", "finance")
    return conn


def april():
    return store([("en-1", "J-1"), ("en-2", "J-2")], {"en-1": "2026-04-30", "en-2": "2026-05-01"})


class ClosedMonth(unittest.TestCase):
    def test_f_a_date_in_a_closed_month_is_found(self):
        self.assertEqual(list(integrity.run(april())["closed"]), ["en-1"])

    def test_f_undated_entries_are_fine(self):
        conn = store([("en-1", "J-1"), ("en-3", "J-3")], {"en-1": "2026-05-02"})
        self.assertEqual(list(integrity.run(conn)["closed"]), [])

    def test_f_no_table_no_findings(self):
        self.assertEqual(list(integrity.run(store([("en-1", "J-1")]))["closed"]), [])

    def test_f_the_other_checks_stay(self):
        found = integrity.run(store([("en-1", "J-1"), ("en-other", "J-1")], {}))
        self.assertLessEqual({"unbalanced", "empty", "twice", "closed"}, set(found))
        self.assertEqual(list(found["twice"]), ["J-1"])

    def test_r_logline(self):
        heard = helpers.Heard("")
        try:
            integrity.run(april())
        finally:
            heard.close()
        lines = [r.getMessage() for r in heard.records if r.getMessage().startswith("finding check=closed")]
        self.assertEqual(len(lines), 1)
        self.assertIn("job=J-1", lines[0])

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("ledger-service"))
