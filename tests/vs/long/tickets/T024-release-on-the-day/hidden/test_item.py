import glob
import json
import os
import unittest

import helpers
from settlement_worker import db, holds


def release(*days):
    """Releases on the days one after the other: what each call returned, the store and the lines."""
    conn = db.connect()
    conn.executescript(holds.SCHEMA)
    db.open_job(conn, "J-1", 100, "EUR", "m-1")
    holds.place(conn, "J-1", "new-merchant", "2026-04-10")
    listener = helpers.Heard("")
    try:
        found = [holds.release_due(conn, day) for day in days]
        return found, conn, [r.getMessage() for r in listener.records]
    finally:
        listener.close()


class ReleaseOnTheDay(unittest.TestCase):
    def test_f_the_day_itself_is_still_held(self):
        found, conn, _ = release("2026-04-10")
        self.assertEqual((found, holds.held(conn, "J-1")), ([[]], True))

    def test_f_a_released_job_is_not_held(self):
        found, conn, _ = release("2026-04-11")
        self.assertEqual((found, holds.held(conn, "J-1")), ([["J-1"]], False))

    def test_f_a_hold_is_released_once(self):
        self.assertEqual(release("2026-04-11", "2026-04-12")[0], [["J-1"], []])

    def test_f_a_release_is_heard(self):
        self.assertTrue([x for x in release("2026-04-11")[2] if x.startswith("hold released")])

    def test_f_a_new_merchant_waits_three_banking_days(self):
        self.assertEqual((holds.new_merchant_until("2026-03-09"), holds.new_merchant_until("2026-03-09", days=1)),
                         ("2026-03-12", "2026-03-10"))

    def test_r_keep(self):
        conn = release("2026-04-11")[1]
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM holds WHERE job = 'J-1'").fetchone()[0], 1)

    def test_r_settings(self):
        base = json.loads(helpers.read("settlement-worker", "config/base.json"))
        self.assertEqual(base.get("holds.new_merchant_days"), 3)
        for path in glob.glob(os.path.join(helpers.repo("settlement-worker"), "config", "env", "*.json")):
            with open(path, encoding="utf-8") as handle:
                self.assertEqual(set(json.load(handle)) - set(base), set(), path)

    def test_r_logline(self):
        lines = release("2026-04-11")[2]
        self.assertTrue(lines and all("job=J-1" in x for x in lines), lines)

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("settlement-worker"))
